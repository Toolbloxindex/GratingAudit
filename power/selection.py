"""Freeze local orientation choices and shortest small repairs before physical tests."""

import argparse
import json
import sys
import time
from pathlib import Path

from inputs import OUT, TARGETS, WAVES, assemble, data, get, np, prepare, save
from oracle import validate
from solver import Case, Move, ceil_rise, edge


def orientations(mask, common):
    return [((mask >> j) & 1) + common for j in range(8)]


class SmallRepair:
    """Minimum change under the fixed parity mask and common quarter turn."""

    def __init__(self, masks, p, g):
        c = Case(masks, p)
        self.p = p
        self.g = g
        self.masks = masks
        self.allowed = []
        self.edges = []
        for i, k in enumerate(c.profiles):
            states = {}
            for base in (0, 1, 2):
                opts = []
                for turn in (0, 1):
                    q = (base + 2 * turn) % 4
                    f = k[q]
                    if f.vertical2 < g * g:
                        continue
                    for x in range(max(-2, f.xlo), min(2, f.xhi) + 1):
                        z = Move(q, x, 0)
                        cost = (int(bool(turn or x)), abs(x), turn, (z,))
                        opts.append((z, cost))
                states[base] = opts
            self.allowed.append(states)
            self.edges.append(
                {
                    (a, b): int(
                        edge(
                            k[a], c.profiles[(i + 1) % 8][b], 80, p, ceil_rise(g * g, p)
                        )[0]
                    )
                    for a in range(4)
                    for b in range(4)
                }
            )

    def best(self, mask, common):
        turns = orientations(mask, common)
        layers = [opts[key] for opts, key in zip(self.allowed, turns)]
        if not all(layers):
            return None
        best = None
        for first, c0 in layers[0]:
            prior = {first: c0}
            for i, layer in enumerate(layers[1:]):
                here = {}
                for nxt, b in layer:
                    costs = [
                        val
                        for z, val in prior.items()
                        if nxt.x - z.x >= self.edges[i][z.q, nxt.q]
                    ]
                    if costs:
                        here[nxt] = tuple(x + y for x, y in zip(min(costs), b))
                if not here:
                    break
                prior = here
            else:
                for z, score in prior.items():
                    if first.x - z.x >= self.edges[-1][z.q, first.q] and (
                        best is None or score < best
                    ):
                        best = score
        if best is None:
            return None
        moves = best[3]
        assert sum(z.x != 0 or z.q != u for z, u in zip(moves, turns)) == best[0]
        assert sum(abs(z.x) for z in moves) == best[1]
        assert sum(z.q != u for z, u in zip(moves, turns)) == best[2]
        return moves


def score_all(js):
    assert js.shape == (11, 8, 2, 2)
    scores = []
    for mask in range(128):
        m = js.copy()
        for i in range(8):
            if (mask >> i) & 1:
                m[:, i, 1, 0] *= -1
                m[:, i, 0, 1] *= -1
        spec = np.square(np.abs(np.fft.fft(m, axis=1, norm="forward"))).sum(axis=2)
        rel = spec[:, 1, :] / spec.sum(axis=1)
        scores.append(
            {
                "mask": mask,
                "mean_abs": float(spec[:, 1, :].mean()),
                "mean_rel": float(rel.mean()),
                "min_rel": float(rel.min()),
            }
        )
    return scores


def choose(i, js):
    ms, height, rec = get(i)
    p, g = TARGETS[i]
    table = score_all(js)
    ctrl = SmallRepair(ms, p, g)
    repaired = {(mask, c): ctrl.best(mask, c) for mask in range(128) for c in (0, 1)}
    for key, moves in repaired.items():
        if moves:
            sq, _ = validate(ms, moves, p, "free")
            assert sq >= g * g, (key, moves, sq)
    for r in table:
        r["feasible"] = [k for k in (0, 1) if repaired[r["mask"], k] is not None]
    nominal = max(table, key=lambda z: z["mean_rel"])
    modified = max((z for z in table if z["feasible"]), key=lambda z: z["mean_rel"])
    error = {
        key: nominal[key] - float(rec[field])
        for key, field in [
            ("min_rel", "eval_metric"),
            ("mean_abs", "metagrating_average_efficiency"),
            ("mean_rel", "metagrating_average_relative_efficiency"),
        ]
    }
    assert max(map(abs, error.values())) <= 0.002, error
    targets = {}
    for role, rank, period, orient in [
        ("original", nominal, 80, (0, 1)),
        ("repair", modified, p, modified["feasible"]),
    ]:
        mask = rank["mask"]
        for c in orient:
            if role == "original":
                moves = [Move(q, 0, 0) for q in orientations(mask, c)]
            else:
                moves = list(repaired[mask, c])
            sq, _ = validate(ms, moves, period, "free")
            if role == "repair":
                assert sq >= g * g
            else:
                assert sq < g * g
            a = assemble(ms, moves, period)
            targets[f"{role}{c}"] = {
                "period_px": period,
                "mask": mask,
                "common": c,
                "local_mean_relative": rank["mean_rel"],
                "moves": moves,
                "clearance_sq": sq,
                "array_sha256": data.sha(a.tobytes()),
            }
    return {
        "id": i,
        "height_um": height,
        "waves_nm": WAVES,
        "target_px": g,
        "public_errors": error,
        "feasible_class_count": sum(bool(z["feasible"]) for z in table),
        "targets": targets,
        "ranking": table,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fetch", action="store_true")
    cli.add_argument(
        "--vendor", type=Path, help="optional trusted directory of Python packages"
    )
    cli.add_argument(
        "--check",
        action="store_true",
        help="check precomputed Jones matrices without a field solve",
    )
    cli.add_argument("--out", type=Path, default=OUT / "selection")
    args = cli.parse_args()
    prepare(args.fetch)
    if args.vendor:
        sys.path.insert(0, str(args.vendor.resolve()))
    if not args.check:
        from optics import official11 as solver

        assert solver.n > 270 and np.allclose(np.array(solver.WAVES) * 1000, WAVES)
        assert solver.fm.__version__.removeprefix("v") == "1.7.1"
    for i in TARGETS:
        path = args.out / f"select-{i}.json"
        started = data.stamp()
        t = time.perf_counter()
        cpu = time.process_time()
        if args.check or path.exists():
            d = json.loads(path.read_bytes())
            js = np.array(d["real"]) + 1j * np.array(d["imag"])
            out = choose(i, js)
            assert json.loads(json.dumps(out)) == d["decision"]
        else:
            ms, h, _ = get(i)
            cached = OUT / "cache" / f"checkpoint-{i}.json"
            if (
                i == 11
                and cached.exists()
                and data.sha(cached.read_bytes())
                == "6696d5299a70664d6c6d58667da9f8c4daab0f69513c39bb43bca45e1c10bea4"
            ):
                saved = json.loads(cached.read_bytes())
                js = np.array(saved["real"]) + 1j * np.array(saved["imag"])
                started = saved["started"]
                cpu -= saved["cpu_s"]
                t -= saved["elapsed"]
                peak = saved["peak"]
            else:
                js = solver.response(ms, h)
                peak = solver.peak()
                if not cached.exists():
                    save(
                        cached,
                        {
                            "real": js.real.tolist(),
                            "imag": js.imag.tolist(),
                            "cpu_s": time.process_time() - cpu,
                            "started": started,
                            "elapsed": time.perf_counter() - t,
                            "peak": peak,
                        },
                    )
            out = choose(i, js)
            assert solver.grade(js)["mask"] == out["targets"]["original0"]["mask"]
            save(
                path,
                {
                    "started_utc": started,
                    "cpu_s": time.process_time() - cpu,
                    "wall_s": time.perf_counter() - t,
                    "real": js.real.tolist(),
                    "imag": js.imag.tolist(),
                    "peak_bytes": max(peak, solver.peak()),
                    "terms": solver.n,
                    "jax": solver.jax.__version__,
                    "fmmax": solver.fm.__version__,
                    "decision": out,
                },
            )
        print(i, out["public_errors"], out["feasible_class_count"], flush=True)
        for k, r in out["targets"].items():
            print(k, r["mask"], r["moves"], r["clearance_sq"], flush=True)


if __name__ == "__main__":
    main()

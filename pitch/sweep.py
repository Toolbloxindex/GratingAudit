"""Replay the frozen pitch study with downloaded or local pinned inputs."""

import argparse
import base64
import hashlib
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import psutil
import scipy
from oracle import validate
from solver import Case

ROOT = Path(__file__).resolve().parent
MODES = ("pad", "slide", "tied", "free")
PANEL = "4603286a55ac289e5fb061102323a059bacdc31fbec65ebb1ee82bb6f8d24cce"


def sha(buf):
    return hashlib.sha256(buf).hexdigest()


def read_design(row, cache, fetch):
    path = cache / f"{row['id']}.json"
    if not path.is_file() and fetch:
        cache.mkdir(exist_ok=True, parents=True)
        assert row["source"].startswith(
            "https://raw.githubusercontent.com/invrs-io/leaderboard/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library/solutions/"
        )
        with urlopen(row["source"], timeout=45) as f:
            data = f.read(1_000_001)
        assert len(data) <= 1_000_000 and sha(data) == row["sha256"]
        path.write_bytes(data)
        time.sleep(0.5)
    b = path.read_bytes()
    assert sha(b) == row["sha256"]
    obj = json.loads(b)["density"][1]
    assert (
        obj["periodic"] == [False, False] and obj["minimum_spacing"] == row["target_px"]
    )
    a = obj["array"][1]
    assert a["shape"] == [8, 80, 80]
    m = np.frombuffer(
        base64.b64decode(a["bytes"], validate=True),
        dtype={"float32": "<f4", "float64": "<f8"}[a["dtype"]],
    )
    assert np.all((m == 0) | (m == 1))
    u = m.astype("u1").reshape(8, 80, 80)
    assert sha(u.tobytes()) == row["mask_hash"]
    return u


def fixed(row, ms):
    c = Case(ms, 80)
    for mode in ("nominal", "tied", "free"):
        bound = round((row["fixed_" + mode] / 5) ** 2)
        assert abs(bound - (row["fixed_" + mode] / 5) ** 2) < 1e-8
        path = c.solve_squared(bound, mode)
        assert path and validate(ms, path, 80, mode)[0] == bound, (row, mode)
        assert not c.solve_squared(bound + 1, mode), (row, mode)


def measure(row, ms):
    g = int(row["target_px"])
    assert g == row["target_px"]
    cases = {p: Case(ms, p) for p in range(80, 90)}
    ans = {
        "id": row["id"],
        "development": row["development"],
        "target_nm": g * 5,
        "primary": not row["development"] and not row["fixed_possible"],
        "self_tied_sq": [z.self_bound(True) for z in cases.values()],
        "self_free_sq": [z.self_bound(False) for z in cases.values()],
    }
    for mode in MODES:
        passed = []
        for p, c in cases.items():
            path = c.solve(g, mode)
            if path:
                sq, edges = validate(ms, path, p, mode)
                assert sq >= g * g, (row["id"], mode, p, path, sq)
                passed.append(
                    {
                        "pitch_nm": p * 5,
                        "moves": path,
                        "min_sq": sq,
                        "distances_sq": edges,
                        "moved": sum(z != (0, 0, 0) for z in path),
                        "translated": sum((z.x, z.y) != (0, 0) for z in path),
                    }
                )
        use = [item["pitch_nm"] for item in passed]
        if use:
            assert use == list(range(use[0], 450, 5))
        ans[mode] = {"first_nm": use[0] if use else None, "placements": passed}
    assert (ans["free"]["first_nm"] == 400) == row["fixed_possible"]
    # Padding is a special case of the slide test, and so on.
    x = [ans[k]["first_nm"] or 999 for k in MODES]
    assert x == sorted(x, reverse=True)
    return ans


def main():
    if not __debug__:
        raise SystemExit("use Python without -O")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=ROOT.parent / "cache" / "raw")
    cli.add_argument(
        "--fetch", action="store_true", help="allow download of missing input files"
    )
    cli.add_argument("--check", action="store_true", help="compare to saved results")
    cli.add_argument(
        "--fixed-only", action="store_true", help="validate the old pitch only"
    )
    args = cli.parse_args()
    buf = (ROOT / "panel.json").read_bytes()
    assert sha(buf) == PANEL
    rows = json.loads(buf)
    assert len(rows) == 36 and sum(r["development"] for r in rows) == 3
    assert {r["id"] for r in rows if r["development"]} == {0, 24, 27}
    designs = [read_design(r, args.cache, args.fetch) for r in rows]
    started = datetime.now(UTC).isoformat()
    start = time.perf_counter()
    cpu = time.process_time()
    for r, ms in zip(rows, designs):
        fixed(r, ms)
    print("Fixed pitch validated at 108 squared optima and 108 upper neighbors.")
    if args.fixed_only:
        return
    results = [measure(r, ms) for r, ms in zip(rows, designs)]
    panel = [r for r in results if r["primary"]]
    assert len(panel) == 9
    counts = {
        mode: sum(r[mode]["first_nm"] is not None for r in panel) for mode in MODES
    }
    n = counts["tied"]
    baseline = max(counts["slide"], counts["pad"])
    summary = {
        "counts": counts,
        "nine": [r["id"] for r in panel],
        "complex_eligible": (n >= 4 and n - baseline >= 2),
        "simple_eligible": (baseline >= 4),
        "settings": 4 * 10 * len(rows),
        "verified": sum(len(r[m]["placements"]) for r in results for m in MODES),
    }
    print(summary)
    for r in results:
        if r["target_nm"] > 60:
            print(
                r["id"],
                "dev" if r["development"] else "primary" if r["primary"] else "control",
                r["target_nm"],
                *(r[m]["first_nm"] for m in MODES),
            )
    seconds = time.process_time() - cpu
    if sys.platform == "win32":
        peak = psutil.Process().memory_info().peak_wset
    else:
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
            1 if sys.platform == "darwin" else 1024
        )
    timing = {
        "started_utc": started,
        "cpu_seconds": seconds,
        "wall_seconds": time.perf_counter() - start,
        "measured": "fixed-pitch checks and complete sweep after input loading",
        "peak_process_bytes": peak,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "python": sys.version,
        "psutil": psutil.__version__,
        "colab_cu": 0,
    }
    print(timing)
    assert seconds < 2700 and peak < 2**30
    for name, obj in [
        ("summary.json", summary),
        ("witnesses.json", results),
        ("cost.json", timing),
    ]:
        path = ROOT / name
        buf = (
            json.dumps(
                obj, sort_keys=True, indent=2 if name != "witnesses.json" else None
            )
            + "\n"
        ).encode()
        if args.check:
            if name != "cost.json":
                assert path.read_bytes() == buf, name
        else:
            with path.open("xb") as f:
                f.write(buf)


if __name__ == "__main__":
    main()

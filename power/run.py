"""Resumable single-worker rectangular field test. No network calls."""

import argparse
import gc
import platform
import sys
import time
from pathlib import Path

import psutil
from analysis import case_name, confirm_waves, read, table_at
from inputs import OUT, ROOT, TARGETS, WAVES, assemble, data, get, np, prepare, save

FILES = OUT / "measurements"
STAGES = ("validate", "endpoints", "coarse", "standard", "confirm")
MEM = 2.7 * 1024**3


def usage():
    mem = psutil.Process().memory_info()
    return int(max(mem.rss, getattr(mem, "peak_wset", 0)))


def cpu():
    files = list(FILES.glob("*.json")) + list((OUT / "selection").glob("select-*.json"))
    files += list((OUT / "failures").glob("*.json"))
    return sum(read(f)["cpu_s"] for f in files)


def one(i, design, nm, rad, precision="f32", subdivision=1, extra_y=False):
    from rectangle import simulate

    path = FILES / case_name(i, design, nm, rad, precision, subdivision, extra_y)
    ms, h, _ = get(i)
    if i == 24:
        a = np.concatenate(ms, axis=0)
        if design == "flat":
            a = np.ones((640, 88), dtype="u1")
        else:
            assert design == "reference"
    else:
        z = read(OUT / "selection" / f"select-{i}.json")["decision"]["targets"][design]
        a = assemble(ms, z["moves"], z["period_px"])
        assert data.sha(a.tobytes()) == z["array_sha256"]
    info = {
        "id": i,
        "design": design,
        "nm": nm,
        "rad": rad,
        "precision": precision,
        "subdivision": subdivision,
        "extra_y": extra_y,
        "array_sha256": data.sha(a.tobytes()),
        "height_um": h,
    }
    if path.exists():
        rec = read(path)
        assert all(rec[k] == v for k, v in info.items())
        return rec
    gc.collect()
    if psutil.virtual_memory().available < 3 * 1024**3:
        raise SystemExit("Paused before solve because available RAM is under 3 GiB")
    if cpu() > 11840:
        raise SystemExit("Ordinary CPU cap, review before further controls")
    boot = data.stamp()
    t = time.perf_counter()
    start = time.process_time()
    try:
        extra = simulate(
            a, h, nm, rad, precision, subdivision, extra_y, control=i == 24
        )
    except Exception as exc:
        save(
            OUT / "failures" / path.name,
            dict(
                **info,
                started=boot,
                error=type(exc).__name__,
                reason=str(exc)[:400],
                cpu_s=time.process_time() - start,
                wall_s=time.perf_counter() - t,
                peak=usage(),
            ),
        )
        raise
    fields = dict(
        **info,
        **extra,
        cpu_s=time.process_time() - start,
        wall_s=time.perf_counter() - t,
        started=boot,
        peak=usage(),
        python=platform.python_version(),
    )
    save(path, fields)
    if fields["peak"] > MEM:
        raise MemoryError(fields["peak"])
    return fields


def validate():
    path = (
        ROOT
        / "optical"
        / "runs"
        / "Optics"
        / "benchmark_24_0_0_0_normal_cpu_f64_1_circular_5.json"
    )
    ref = read(path)
    z = one(24, "reference", 650, 5, "f64")
    assert z["array_sha256"] == ref["layout_sha256"]
    for k in ("relative", "absolute"):
        assert max(abs(a - b) for a, b in zip(z[k], ref[k][-1])) < 1e-6
    uni = one(24, "flat", 450, 3, "f64")
    assert max(uni["absolute"]) < 1e-6
    # Lossless normal-incidence Airy formula for the flat slab.
    ns = uni["n_substrate"]
    n = uni["epsilon_design"] ** 0.5
    rr = (ns - n) / (ns + n) * (n - 1) / (n + 1)
    amp = (2 * ns / (ns + n)) * (2 * n / (n + 1))
    phi = 4 * np.pi * n * uni["height_um"] / 0.45
    trans = (amp * amp) / (1 + rr * rr + 2 * rr * np.cos(phi)) / ns
    assert max(abs(v - trans) for v in uni["transmitted"]) < 1e-6
    print("Reference and homogeneous slab controls passed", flush=True)


def endpoints(targets):
    use = "f32"
    for i, opts in targets.items():
        name = min(k for k in opts if k.startswith("repair"))
        for nm in (450, 650):
            a = one(i, name, nm, 5, "f64")
            b = one(i, name, nm, 5, "f32")
            c = one(i, name, nm, 5, "f64", 2)
            for key, metric in [("relative", min), ("absolute", np.mean)]:
                if abs(metric(a[key]) - metric(b[key])) > 0.001:
                    use = "f64"
                if abs(metric(a[key]) - metric(c[key])) > 0.01:
                    raise RuntimeError(f"unresolved pixel quadrature at {i} {nm} {key}")
    return use


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--vendor", type=Path, help="optional trusted directory of CPU Python packages"
    )
    cli.add_argument("--through", choices=STAGES, default="confirm")
    args = cli.parse_args()
    prepare()
    if args.vendor:
        sys.path.insert(0, str(args.vendor.resolve()))
    validate()
    if args.through == "validate":
        return
    targets = {
        i: read(OUT / "selection" / f"select-{i}.json")["decision"]["targets"]
        for i in TARGETS
    }
    precision = endpoints(targets)
    print("Endpoint controls passed", precision, flush=True)
    if args.through == "endpoints":
        return
    for rad, phase in ((5, "coarse"), (6, "standard")):
        for i, opts in targets.items():
            for nm in WAVES:
                for name in sorted(opts):
                    one(i, name, nm, rad, precision)
            _, summary = table_at(FILES, i, opts, rad, precision)
            print(rad, i, summary, flush=True)
        if args.through == phase:
            return
    for i, opts in targets.items():
        _, winner = table_at(FILES, i, opts, 6, precision)
        for nm in confirm_waves(winner):
            for name in winner["pair"]:
                one(i, name, nm, 7, precision)
                if round(opts[name]["period_px"] * 7 / 80) != 7:
                    one(i, name, nm, 7, precision, extra_y=True)
    print("Complete", cpu(), flush=True)


if __name__ == "__main__":
    main()

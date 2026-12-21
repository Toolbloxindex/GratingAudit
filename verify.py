"""Replay optical receipt checks and optional raw layout proofs. No network calls."""

import argparse, csv, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent


def run(*args, folder=BASE):
    print(">", *args, flush=True)
    env = {
        **os.environ,
        "PYTHONUTF8": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
    }
    subprocess.run(args, cwd=folder, env=env, check=True)


def compare(a, b):
    assert a == b, (a, b)


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def jsonfile(f):
    return json.loads(f.read_bytes())


def init(out):
    """Make an empty output tree for a fresh numerical replay without overwriting prior measurements."""
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True)
    files = [
        "pitch/panel.json",
        "power/PLAN.md",
        "optical/runs/Optics/benchmark_24_0_0_0_normal_cpu_f64_1_circular_5.json",
    ]
    for d in ["power", "pitch", "optical/optics"]:
        files.extend(p.relative_to(BASE) for p in (BASE / d).glob("*.py"))
    for src in files:
        dest = out / src
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BASE / src, dest)
    for folder in ["cache/raw", "cache/optics"]:
        for p in (BASE / folder).glob("*"):
            if p.name not in ["tio2.csv", "leaderboard.txt"] + [
                str(i) + ".json" for i in range(42)
            ]:
                continue
            dest = out / folder / p.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dest)
    print("New field replay folder", out)


def main():
    if not __debug__:
        raise SystemExit("Run Python without -O")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--node",
        action="store_true",
        help="Exercise the offline JavaScript viewers, including all 1,800 placements.",
    )
    cli.add_argument(
        "--raw", type=Path, help="Pass the directory of all 42 numbered public designs."
    )
    cli.add_argument(
        "--prepare",
        type=Path,
        help="Create a deliberately separate folder for fresh field solves after checking the shipped results.",
    )
    opt = cli.parse_args()
    idx = jsonfile(BASE / "optical/CHECKSUMS.json")
    for k, h in idx.items():
        p = BASE / "optical" / k
        assert p.resolve().is_relative_to((BASE / "optical").resolve())
        compare(sha(p), h)
    compare(
        sha(BASE / "power/PLAN.md"),
        "d828c358231a1a97990a6260ad408fc1e5996838aa17f161d7f5e0450b40aa1e",
    )
    compare(
        sha(BASE / "pitch/PLAN.md"),
        "5e901fae3297742d69972981e66d4fc29381c877867dc4306ee69c20724310b9",
    )
    compare(
        sha(BASE / "power/score.json"),
        "f9081bfff7b49969f2fcec6e763e2a5341fcfc78546803efc69be86f469a0453",
    )
    py = [sys.executable, "-B", "-S"]
    run(*py, "power/score.py", "--check")
    run(*py, "viewer/build.py", "--check")
    run(*py, "viewer/overview.py", "--check")
    run(*py, "-m", "optics.validate", folder=BASE / "optical")
    raw = []
    if opt.raw is not None:
        raw = ["--raw", str(opt.raw.resolve())]
        for script in [
            "verify",
            "test_verify",
            "examples",
            "verify_pitch",
            "control_pitch",
        ]:
            run(*py, "continuous/" + script + ".py", *raw)
    if opt.node:
        run("node", "viewer/test.cjs")
        run(*py, "viewer/check_export.py", "--test", *raw)
        run("node", "exhibit/check.cjs", folder=BASE / "optical")
        run(
            "node",
            "exhibit/check_clearance.cjs",
            "--synthetic",
            folder=BASE / "optical",
        )
    print(
        "Verified",
        len(idx),
        "hashed optical files and both locked pitch and power studies.",
    )
    if opt.raw is None:
        print(
            "Source-mask geometry checks omitted. Use --raw with the numbered inputs."
        )
    if opt.prepare:
        init(opt.prepare.resolve())


if __name__ == "__main__":
    main()

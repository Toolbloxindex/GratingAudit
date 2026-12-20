"""Independent receipt checks and prespecified classification, Python standard library."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

from analysis import WAVES, case_name, confirm_waves, grade, read, table_at

ROOT = Path(__file__).resolve().parent
FILES = ROOT / "measurements"
TOLS = {"f32": 0.001, "f64": 0.000001}
SELECT = (11, 32)


def close(x, y, tol=1.0e-11):
    if abs(x - y) > tol or not math.isfinite(x) or not math.isfinite(y):
        raise ValueError((x, y))


def validate(file, choices):
    x = read(file)
    i = x["id"]
    prec = x["precision"]
    tol = TOLS[prec]
    nm = x["nm"]
    name = x["design"]
    rad = x["rad"]
    assert file.name == case_name(
        i, name, nm, rad, prec, x["subdivision"], x["extra_y"]
    )
    assert nm in WAVES
    if i != 24:
        q = choices[i]["decision"]
        a = q["targets"][name]
        assert (
            a["array_sha256"] == x["array_sha256"] and x["height_um"] == q["height_um"]
        )
        assert a["period_px"] * 5 == (
            400 if name.startswith("original") else {11: 440, 32: 410}[i]
        )
        assert (a["clearance_sq"] >= q["target_px"] ** 2) == name.startswith("repair")
        close(a["period_px"] * 0.005, x["period_um"][1])
    else:
        assert name in ("reference", "flat") and x["efficiency_error"] <= tol
        if name == "flat":
            assert max(x["absolute"]) < 1e-6
            n = math.sqrt(x["epsilon_design"])
            n0 = x["n_substrate"]
            r1 = (n0 - n) / (n0 + n)
            r2 = (n - 1) / (n + 1)
            t = (2 * n0 / (n0 + n)) * (2 * n / (n + 1))
            den = abs(
                1
                + r1
                * r2
                * complex(
                    math.cos(4 * math.pi * n * x["height_um"] / 0.45),
                    math.sin(4 * math.pi * n * x["height_um"] / 0.45),
                )
            )
            for z in x["transmitted"]:
                close(z, (t / den) ** 2 / n0, 1e-6)
        else:
            baseline = read(
                ROOT.parent
                / "optical/runs/Optics/benchmark_24_0_0_0_normal_cpu_f64_1_circular_5.json"
            )
            for k in ("relative", "absolute"):
                for actual, ref in zip(x[k], baseline[k][-1], strict=True):
                    close(actual, ref, 1e-6)
    assert x["peak"] < 2.7 * 1024**3 and x["cpu_s"] > 0 and x["wall_s"] > 0
    assert x["basis_error"] <= tol and x["energy_error"] <= tol
    assert x["orders"][0] == 8 * rad
    ym = round(rad * x["period_um"][1] / 0.4) if x["extra_y"] else rad
    assert x["orders"][1] == ym
    a, b = x["orders"]
    assert x["terms"] == sum(
        (u * b) ** 2 + (v * a) ** 2 <= (a * b) ** 2
        for u in range(-a, a + 1)
        for v in range(-b, b + 1)
    )
    close(x["period_um"][0], 3.2)
    for k in (
        "absolute",
        "relative",
        "transmitted",
        "reflected",
        "reflected_transverse",
        "linear_absolute",
    ):
        assert len(x[k]) == 2 and all(0 <= z <= 1 + tol for z in x[k])
    for j in (0, 1):
        close(x["transmitted"][j] + x["reflected"][j], 1.0, tol)
        close(x["absolute"][j], x["relative"][j] * x["transmitted"][j])
        assert x["reflected_transverse"][j] <= x["reflected"][j] + tol
    close(mean(x["absolute"]), mean(x["linear_absolute"]), tol)
    for medium, n in (("air", 1.0), ("silica", x["n_substrate"])):
        distances = {
            (u, v): n * n
            - (u * nm / 3200) ** 2
            - (v * nm / (1000 * x["period_um"][1])) ** 2
            for u in range(-14, 15)
            for v in range(-4, 5)
        }
        cut = x["cutoffs"][medium]
        close(distances[tuple(cut["order"])], cut["n2_minus_kt2"])
        close(min(map(abs, distances.values())), abs(cut["n2_minus_kt2"]))
        assert abs(cut["n2_minus_kt2"]) >= 1.0e-10
        assert sum(d > 0 for d in distances.values()) == x["propagating"][medium]
    return x


def checked(choices):
    rows = [validate(f, choices) for f in sorted(FILES.glob("*.json"))]
    assert len([r for r in rows if r["id"] == 24]) == 2
    timing = sum(d["cpu_s"] for d in choices.values()) + sum(x["cpu_s"] for x in rows)
    top = max(r["peak"] for r in rows)
    failures = [read(f) for f in sorted((ROOT / "failures").glob("*.json"))]
    timing += sum(x["cpu_s"] for x in failures)
    assert timing <= 15600
    extrema = {}
    for i, rec in choices.items():
        assert rec["fmmax"].removeprefix("v") == "1.7.1" and rec["terms"] == 293
        d = rec["decision"]
        assert d["waves_nm"] == list(WAVES) and d["id"] == i
        assert {k["mask"] for k in d["ranking"]} == set(range(128))
        best = max(d["ranking"], key=lambda x: x["mean_rel"])
        select = max(
            (k for k in d["ranking"] if k["feasible"]), key=lambda x: x["mean_rel"]
        )
        assert set(d["targets"]) == {"original0", "original1"} | {
            "repair" + str(c) for c in select["feasible"]
        }
        assert all(
            t["mask"] == (best if name.startswith("original") else select)["mask"]
            for name, t in d["targets"].items()
        )
        assert max(map(abs, d["public_errors"].values())) <= 0.002
        first = min(k for k in d["targets"] if k.startswith("repair"))
        diffs = []
        for nm in (450, 650):
            a, b, c = (
                read(FILES / case_name(i, first, nm, 5, precision, sub))
                for precision, sub in (("f64", 1), ("f32", 1), ("f64", 2))
            )
            for k, fun in [("absolute", mean), ("relative", min)]:
                diffs.append(
                    {
                        "nm": nm,
                        "measure": k,
                        "precision_pp": 100 * abs(fun(a[k]) - fun(b[k])),
                        "quadrature_pp": 100 * abs(fun(a[k]) - fun(c[k])),
                    }
                )
        assert max(v["quadrature_pp"] for v in diffs) <= 1.0
        extrema[i] = diffs
    cost = {
        "field_cpu_s": sum(x["cpu_s"] for x in rows),
        "selection_cpu_s": sum(d["cpu_s"] for d in choices.values()),
        "failed_solve_cpu_s": sum(x["cpu_s"] for x in failures),
        "cpu_s": timing,
        "elapsed_segments_s": sum(x["wall_s"] for x in rows)
        + sum(d["wall_s"] for d in choices.values())
        + sum(x["wall_s"] for x in failures),
        "peak_process_bytes": max([top] + [d["peak_bytes"] for d in choices.values()]),
        "cu": 0,
    }
    precision = (
        "f64"
        if max(v["precision_pp"] for group in extrema.values() for v in group) > 0.1
        else "f32"
    )
    return {
        "checks": extrema,
        "cost": cost,
        "precision": precision,
        "solves": len(rows),
        "max_basis_error": max(x["basis_error"] for x in rows),
        "max_energy_error": max(x["energy_error"] for x in rows),
        "nearest_grazing": min(
            abs(v["n2_minus_kt2"]) for x in rows for v in x["cutoffs"].values()
        ),
    }


def confirm(i, choices, precision):
    targets = choices[i]["decision"]["targets"]
    t5, g5 = table_at(FILES, i, targets, 5, precision)
    t6, g6 = table_at(FILES, i, targets, 6, precision)
    pair = g6["pair"]
    lower = grade(t5, pair)
    high = []
    for nm in confirm_waves(g6):
        a, b = [read(FILES / case_name(i, name, nm, 7, precision)) for name in pair]
        delta = 100 * (mean(b["absolute"]) - mean(a["absolute"]))
        shift = delta - g6["by_wave_pp"][WAVES.index(nm)]
        cut = 0.0
        wider = round(targets[pair[1]]["period_px"] * 7 / 80) != 7
        if wider:
            extended = read(
                FILES / case_name(i, pair[1], nm, 7, precision, extra_y=True)
            )
            cut = 100 * (mean(extended["absolute"]) - mean(b["absolute"]))
        high.append(
            {
                "nm": nm,
                "delta_pp": delta,
                "drift_pp": shift,
                "extra_cutoff": wider,
                "extra_cutoff_change_pp": cut if wider else None,
            }
        )
    unstable = []
    if any(v["passes"] != g6["passes"] for v in (g5, lower)):
        unstable.append("gate changed")
    if g5["pair"] != pair:
        unstable.append("orientation changed")
    if max(abs(x["drift_pp"]) for x in high) > 1.0:
        unstable.append("Fourier drift")
    if max(abs(x["extra_cutoff_change_pp"] or 0.0) for x in high) > 1.0:
        unstable.append("transverse cutoff changed")
    verdict = (
        "INCONCLUSIVE" if unstable else "PASS" if all(g6["passes"].values()) else "STOP"
    )
    return {
        "coarse": t5,
        "standard": t6,
        "winner5": g5,
        "winner6": g6,
        "matched5": lower,
        "check7": high,
        "unstable": unstable,
        "decision": verdict,
    }


def main():
    if not __debug__:
        raise SystemExit("Run Python without -O")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--controls", action="store_true", help="validate available controls only"
    )
    cli.add_argument("--check", action="store_true", help="verify stored summary")
    args = cli.parse_args()
    choices = {i: read(ROOT / "selection" / f"select-{i}.json") for i in SELECT}
    result = checked(choices)
    if args.controls:
        print(result)
        return
    cases = {i: confirm(i, choices, result["precision"]) for i in SELECT}
    decisions = {r["decision"] for r in cases.values()}
    overall = (
        "STOP"
        if "STOP" in decisions
        else "INCONCLUSIVE"
        if "INCONCLUSIVE" in decisions
        else "PROMISING"
    )
    result.update(rows=cases, decision=overall)
    captured = json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
    path = ROOT / "score.json"
    if args.check:
        expected = json.loads(path.read_bytes())

        def compare(record, reference):
            if isinstance(record, dict):
                assert set(record) == set(reference)
                for k, v in record.items():
                    compare(v, reference[k])
            elif isinstance(record, list):
                for v, w in zip(record, reference, strict=True):
                    compare(v, w)
            elif isinstance(record, float):
                close(record, reference, 1e-8)
            else:
                assert record == reference

        compare(json.loads(captured), expected)
    else:
        with path.open("xb") as f:
            f.write(captured.encode())
    for i, row in cases.items():
        print(i, row["decision"], row["winner6"]["delta_pp"], row["unstable"])
    print(overall, result["cost"], hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()

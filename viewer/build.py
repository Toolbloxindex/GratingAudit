"""Assemble the offline report using only checked numerical results. Standard library."""

import argparse
import hashlib
import html
import json
import re
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DEST = BASE / "GratingAudit.html"
WAVES = list(range(450, 651, 20))


def raw(p):
    return json.loads(p.read_bytes())


def txt(p):
    return p.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip()


def validate(study):
    """Check all display selections against externally generated proofs and frozen ledgers."""
    time = raw(BASE / "pitch/witnesses.json")
    proof = [
        json.loads(line)
        for line in (BASE / "continuous/pitch_proofs.jsonl").read_bytes().splitlines()
    ]
    panel = raw(BASE / "pitch/panel.json")
    assert len(time) == len(panel) == len(proof) == len(study["items"]) == 36
    for d, pr, r, s in zip(time, proof, study["items"], panel, strict=True):
        assert d["id"] == pr["i"] == s["id"] == r["id"] and d["primary"] == r["primary"]
        assert (
            d["target_nm"] == pr["target_px"] * 5 == s["target_px"] * 5 == r["target"]
        )
        assert (r["sha256"], r["mask"], r["source"]) == (
            s["sha256"],
            s["mask_hash"],
            s["source"],
        )
        assert len(r["shapes"]) == 8 and all(
            re.fullmatch(r"[0-9M., Z]+", p) for p in r["shapes"]
        )
        assert len(r["timeline"]) == 10
        for name in ("pad", "slide", "free"):
            v = pr[name]["first_px"]
            assert (
                r["first"][study["methods"].index(name)]
                == d[name]["first_nm"]
                == (5 * v if v else None)
            )
        for k, frame in enumerate(r["timeline"]):
            p = 400 + 5 * k
            assert len(frame) == 5
            for j, h in enumerate(frame):
                first = r["first"][j]
                if h is None:
                    assert j != 0 and (first is None or first > p)
                    continue
                view = r["views"][h]
                i, t, dy, x, y, X, Y = view["contact"]
                assert (
                    view["sq"] == (X - x) ** 2 + (Y - y) ** 2
                    and 0 <= i <= 7
                    and t in (i, (i + 1) % 8)
                )
                assert abs(dy) in (0, p // 5)
                good = view["sq"] * 25 >= r["target"] ** 2
                assert good == (first is not None and first <= p)
                assert j == 0 or good
                moves = view["moves"]
                assert len(moves) == 8 and all(0 <= q < 4 for q, _, _ in moves)
                if j == 0:
                    assert all(z == [0, 0, 0] for z in moves)
                if j in (1, 2):
                    assert len({q for q, _, _ in moves}) == 1 and moves[0][0] < 2
                if j == 3:
                    assert len({q % 2 for q, _, _ in moves}) == 1
                if j < 4:
                    assert all(
                        abs(dx) <= max(0, j - 1) and dy == 0 for q, dx, dy in moves
                    )
    primary = [r for r in study["items"] if r["primary"]]
    assert len(primary) == 9
    assert [sum(bool(r["first"][j]) for r in primary) for j in range(1, 5)] == [
        4,
        7,
        8,
        8,
    ]


def power():
    o5 = raw(BASE / "optical/runs/Optics/O5_score.json")
    pair = o5["pairs"]["nominal"][-1]
    result = []
    assert all(r["terms"] == 1207 and r["wavelengths"] == WAVES for r in pair)
    curves = [
        {
            "absolute": list(map(mean, r["absolute"])),
            "relative": list(map(min, r["relative"])),
        }
        for r in pair
    ]
    assert sum(x > y for x, y in zip(curves[0]["absolute"], curves[1]["absolute"])) == 7
    result.append(
        {
            "title": "Row 24 · Common 90° turn",
            "resolution": "1,207 modes",
            "labels": ["Supplied · 400 nm", "Common turn · 400 nm"],
            "curves": curves,
            "note": "Development example. A common turn is tied in the isolated model. In a coupled simulation it raised useful light at 630 nm and lowered it at 650 nm. Both layouts fall short of the optional 120 nm clearance. This example tests a turn alone.",
        }
    )
    path = BASE / "power/score.json"
    if path.exists():
        for key, d in raw(path)["rows"].items():
            study = raw(BASE / f"power/selection/select-{key}.json")["decision"]
            a, b = d["winner6"]["pair"]
            repair = study["targets"][b]
            p = repair["period_px"] * 5
            assert a == "original0" and b == "repair0"
            assert study["targets"][a]["moves"] == [[0, 0, 0]] * 8
            item = next(
                row
                for row in raw(HERE / "records.json")["items"]
                if row["id"] == int(key)
            )
            h = item["timeline"][(p - 400) // 5][3]
            witness = item["views"][h]
            assert (
                witness["sq"] == repair["clearance_sq"]
                and witness["moves"] == repair["moves"]
            )
            checks = d["winner6"]
            maximum = max(abs(rec["drift_pp"]) for rec in d["check7"])
            cut = max(abs(rec["extra_cutoff_change_pp"] or 0.0) for rec in d["check7"])
            gate = dict(
                row=int(key),
                pitch=p,
                values=checks["delta_pp"],
                result=d["decision"],
                passed=checks["passes"],
                drift=maximum,
                cut=cut,
                control=[dict(nm=r["nm"], delta=r["delta_pp"]) for r in d["check7"]],
                moves=repair["moves"],
                sha=repair["array_sha256"],
            )
            note = "Before simulation, the geometries were fixed by layout feasibility and the isolated-cell score. The comparison uses the best 11-color mean absolute power on each side. "
            note += {
                "STOP": "The repair missed the optical tolerances.",
                "PASS": "The repair met the pilot tolerances on this grid.",
                "INCONCLUSIVE": "Numerical sensitivity leaves the decision unresolved.",
            }[d["decision"]]
            curves = [
                {
                    "absolute": d["standard"][idx]["by_wave"],
                    "relative": d["standard"][idx]["worst_by_wave"],
                }
                for idx in (a, b)
            ]

            def label(k):
                return "turned" if k[-1] == "1" else "selected layout"

            result.append(
                {
                    "title": f"Row {key} · Repair to {p} nm",
                    "labels": [f"400 nm · {label(a)}", f"{p} nm · {label(b)}"],
                    "resolution": "885 modes",
                    "audit": gate,
                    "curves": curves,
                    "note": note,
                }
            )
    return result


def repairs():
    """Package actual two-input efficiencies. The reader recomputes all summaries."""
    score = raw(BASE / "optical/runs/Optics/O12b_score.json")
    assert score["complete_success"] and score["cost"]["n"] == 156
    output = {}
    for case in score["cases"]:
        key = str(case["idx"])
        row = score["results"][key]
        assert score["decision"][key]["passes"]
        entry = dict(
            template=case["starting_template"],
            waves=WAVES,
            fresh=row["7"]["new"]["colors"],
            methods=[],
        )
        for name in ("template", "x_area", "x_cheap"):
            item = case["masks"][name]
            assert name == "template" or item["gap_nm"] >= 80
            curves = {}
            for level, n in [("6", 885), ("7", 1207)]:
                assert row[level]["all"]["colors"] == WAVES
                data = row[level]["all"]["measurements"][name]
                curve = data["absolute"]
                assert len(curve) == 11 and all(
                    len(x) == 2 and 0 <= min(x) <= max(x) <= 1 for x in curve
                )
                assert abs(mean(map(mean, curve)) - data["mean_abs"]) < 1e-12
                curves[str(n)] = curve
            entry["methods"].append(
                dict(
                    displaced=item["changed_template"] // 2,
                    pixels=item["occupied"],
                    gap=item["gap_nm"],
                    curves=curves,
                )
            )
        output[key] = entry
    assert sorted(output) == ["15", "31"]
    return output


def build():
    if not __debug__:
        raise SystemExit("Run without -O")
    doc = txt(HERE / "index.html")
    d = raw(HERE / "records.json")
    validate(d)
    d["power"] = power()
    d["repairs"] = repairs()
    js = txt(HERE / "viewer.js")
    assert js.count("/*POWER*/") == 1
    js = (
        txt(HERE / "repairs.js")
        + "\n"
        + js.replace("/*POWER*/", txt(HERE / "power.js"))
    )
    for tag, value in [
        ("CSS", txt(HERE / "style.css")),
        ("LICENSE", html.escape(txt(BASE / "optical/exhibit/INVRS-LICENSE.txt"))),
        (
            "JSON",
            json.dumps(
                d,
                ensure_ascii=True,
                allow_nan=False,
                separators=(",", ":"),
                sort_keys=True,
            ).replace("<", "\\u003c"),
        ),
        ("JS", js),
    ]:
        token = "@@" + tag + "@@"
        assert doc.count(token) == 1 and "</script" not in value.lower()
        doc = doc.replace(token, value)
    assert "@@" not in doc and "connect-src 'none'" in doc and "<script src" not in doc
    return (doc + "\n").encode()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    buf = build()
    if args.check:
        assert DEST.read_bytes() == buf
    else:
        DEST.write_bytes(buf)
    print(DEST.name, len(buf), hashlib.sha256(buf).hexdigest())

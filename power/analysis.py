"""Shared comparison rules. No solver imports."""

import json
from pathlib import Path
from statistics import mean

WAVES = tuple(range(450, 651, 20))


def case_name(i, design, nm, rad, precision="f32", subdivision=1, extra_y=False):
    return f"{i}-{design}-{nm}-{rad}-{precision}-{subdivision}-{'wider' if extra_y else 'base'}.json"


def details(rows):
    assert [r["nm"] for r in rows] == list(WAVES)
    u = [mean(r["absolute"]) for r in rows]
    v = [min(r["relative"]) for r in rows]
    return {
        "mean_abs": mean(u),
        "min_abs": min(u),
        "min_relative": min(v),
        "min_abs_nm": WAVES[u.index(min(u))],
        "min_relative_nm": WAVES[v.index(min(v))],
        "by_wave": u,
        "worst_by_wave": v,
    }


def grade(table, pair):
    a, b = (table[t] for t in pair)
    diff = [100 * (v - u) for u, v in zip(a["by_wave"], b["by_wave"])]
    changes = {k: 100 * (b[k] - a[k]) for k in ("mean_abs", "min_abs", "min_relative")}
    changes["worst_drop"] = min(diff)
    gates = dict(zip(changes, (2, 5, 5, 8)))
    return {
        "pair": pair,
        "delta_pp": changes,
        "passes": {k: changes[k] >= -v for k, v in gates.items()},
        "by_wave_pp": diff,
        "worst_drop_nm": WAVES[diff.index(min(diff))],
        "largest_change_nm": WAVES[max(range(len(diff)), key=lambda i: abs(diff[i]))],
    }


def read(path):
    return json.loads(Path(path).read_bytes())


def table_at(path, i, targets, rad, precision):
    table = {}
    for design in sorted(targets):
        rows = [read(path / case_name(i, design, nm, rad, precision)) for nm in WAVES]
        for r in rows:
            assert r["design"] == design and r["id"] == i and r["rad"] == rad
            assert r["array_sha256"] == targets[design]["array_sha256"]
        table[design] = details(rows)
    pair = [
        max(
            (k for k in table if k.startswith(group)),
            key=lambda k: table[k]["mean_abs"],
        )
        for group in ("original", "repair")
    ]
    return table, grade(table, pair)


def confirm_waves(grade6):
    return sorted({450, 550, 650, grade6["largest_change_nm"]})

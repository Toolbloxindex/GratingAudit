"""Create small display diagrams and exact numerical distances for the pitch viewer.

Run with supplied source files. Contours are deliberately simplified and must not
be used to reconstruct masks or estimate clearance. The numerical arrays are
audited separately against the unsimplified masks.
"""

import argparse
import csv
import hashlib
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(BASE / "power"), str(BASE / "pitch")]
import numpy as np
from oracle import vertices
from scipy.spatial import cKDTree
from selection import SmallRepair
from solver import Move
from sweep import PANEL, read_design, sha

DEFAULT = HERE / "records.json"
MODES = ("stored", "pad", "straight1", "slide", "free")


def draw(lib):
    """Same 0.75-pixel tolerance as the original exhibit. Array y grows down here."""
    import cv2 as cv

    cv.setNumThreads(1)
    output = []
    for mask in lib:
        raster = np.repeat(np.repeat(mask.T.astype("u1"), 6, axis=0), 6, axis=1)
        edges, _ = cv.findContours(raster, cv.RETR_CCOMP, cv.CHAIN_APPROX_SIMPLE)
        pieces = []
        for edge in edges:
            corners = (cv.approxPolyDP(edge, 4.5, True)[:, 0, :] + 0.5) / 6.0
            if len(corners) >= 3:
                pieces.append(
                    "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in corners) + "Z"
                )
        assert pieces
        output.append("".join(pieces))
    return output


def edge_contact(bank, i, j, dy, dx):
    a = bank[i]
    b = bank[j] + [dx, dy]
    tree = cKDTree(a)
    d, index = tree.query(b, k=1, workers=1)
    # Choose the earliest corner in the right-hand mask, then the earliest exact
    # minimizer on the left. The result is independent of neighbor tie ordering.
    k = int(np.argmin(d))
    sq = round(d[k] ** 2)
    t = ((a - b[k]) ** 2).sum(axis=1)
    h = int(np.argmin(t))
    assert int(t[h]) == sq and int(t[index[k]]) == sq
    p = a[h] + [80 * i, 0]
    q = b[k] + [80 * i, 0]
    return (sq, i, j, dy, *p.tolist(), *q.tolist())


def witness(ms, moves, p):
    bank = [vertices(m, z, p, 6) for m, z in zip(ms, moves, strict=True)]
    candidates = []
    for i in range(8):
        candidates.append(edge_contact(bank, i, i, p, 0))
        for y in (0, p, -p):
            candidates.append(edge_contact(bank, i, (i + 1) % 8, y, 80))
    low = min(candidates)
    return {"sq": low[0], "contact": list(low[1:]), "moves": [list(z) for z in moves]}


def rank_moves(path):
    return (
        sum(z != (0, 0, 0) for z in path),
        sum(abs(z.x) + abs(z.y) for z in path),
        tuple(path),
    )


def options(ms, p, g, reference):
    """Choose one readable example without changing the saved feasibility trials."""
    stored = [Move(0, 0, 0)] * 8
    nominal = witness(ms, stored, p)
    if nominal["sq"] >= g * g:
        return [nominal] * len(MODES)
    options = [nominal]
    turned = witness(ms, [Move(1, 0, 0)] * 8, p)
    options.append(turned if turned["sq"] >= g * g else None)
    if options[-1]:
        options.extend([options[-1]] * 3)
        return options
    geometry = SmallRepair(ms, p, g)
    large = [m for c in (0, 1) if (m := geometry.best(0, c))]
    for layer in geometry.allowed:
        for q in layer:
            layer[q] = [(m, c) for m, c in layer[q] if m.q == q and abs(m.x) <= 1]
    small = [m for c in (0, 1) if (m := geometry.best(0, c))]
    if small:
        options.append(witness(ms, min(small, key=rank_moves), p))
    else:
        options.append(None)
    if large:
        options.append(options[-1] or witness(ms, min(large, key=rank_moves), p))
    else:
        options.append(None)
    if options[-1]:
        options.append(options[-1])
    else:
        z = next(
            (r for r in reference["free"]["placements"] if r["pitch_nm"] == p * 5), None
        )
        options.append(witness(ms, z["moves"], p) if z else None)
    for doc in options[1:]:
        if doc:
            assert doc["sq"] >= g * g
    return options


def produce(item, reference, ctrl, raw):
    ms = read_design(item, raw, False)
    i = item["id"]
    g = item["target_px"]
    result = {
        "id": i,
        "dev": item["development"],
        "primary": reference["primary"],
        "target": g * 5,
        "stored": item["fixed_nominal"],
        "free": item["fixed_free"],
        "tied": item["fixed_tied"],
        "source": item["source"],
        "sha256": item["sha256"],
        "mask": item["mask_hash"],
        "shapes": draw(ms),
        "views": [],
        "timeline": [],
    }
    for p in range(80, 90):
        docs = options(ms, p, g, reference)
        cell = []
        for m, z in zip(MODES, docs, strict=True):
            if m != "stored":
                if m == "straight1":
                    expected = ctrl[m] != "none" and int(ctrl[m]) <= p * 5
                else:
                    expected = (reference[m]["first_nm"] or 999) <= p * 5
                assert (z is not None) == expected, (i, p, m)
            if z is None:
                cell.append(None)
            else:
                if z not in result["views"]:
                    result["views"].append(z)
                cell.append(result["views"].index(z))
        result["timeline"].append(cell)
    result["first"] = []
    for idx, mode in enumerate(MODES):
        val = next(
            (
                400 + 5 * k
                for k, frame in enumerate(result["timeline"])
                if frame[idx] is not None and result["views"][frame[idx]]["sq"] >= g * g
            ),
            None,
        )
        result["first"].append(val)
    assert result["first"][1] == reference["pad"]["first_nm"]
    assert (
        result["first"][-2]
        == reference["tied"]["first_nm"]
        == reference["slide"]["first_nm"]
    )
    assert (
        abs(math.sqrt(result["views"][0]["sq"]) * 5 - item["fixed_nominal"]) < 1.0e-10
    )
    return result


def main():
    if not __debug__:
        raise SystemExit("run without -O")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path, default=BASE / "cache/raw")
    cli.add_argument(
        "--vendor", type=Path, help="optional trusted directory of Python packages"
    )
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.vendor:
        sys.path.insert(0, str(args.vendor.resolve()))
    panel = (BASE / "pitch/panel.json").read_bytes()
    assert sha(panel) == PANEL
    ref = (BASE / "pitch/witnesses.json").read_bytes()
    assert (
        sha(ref) == "b0957df0e714f23efa2f28856a79d2134199c8a23469745d9af66e636fdf2193"
    )
    rows = {r["id"]: r for r in json.loads(ref)}
    raw = (BASE / "continuous/pitch_baseline.log").read_text().splitlines()
    control = {int(v["row"]): v for v in csv.DictReader(raw[1:38])}
    assert len(control) == 36
    results = []
    for item in json.loads(panel):
        i = item["id"]
        r = produce(item, rows[i], control[i], args.raw)
        results.append(r)
        print(i, r["first"], round(time.process_time(), 2), flush=True)
    obj = {"methods": MODES, "items": results}
    out = (
        json.dumps(obj, ensure_ascii=True, separators=(",", ":"), sort_keys=True) + "\n"
    ).encode()
    if args.check:
        assert out == DEFAULT.read_bytes()
    else:
        with DEFAULT.open("xb") as f:
            f.write(out)
    print("Verified", len(results), "display rows.", hashlib.sha256(out).hexdigest())


if __name__ == "__main__":
    main()

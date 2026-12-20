"""Verify a saved GratingAudit JSON against the frozen results and optionally the original mask.

Run with Python 3.11+. This checker needs no third-party packages.
"""

import argparse
import base64
import hashlib
import json
import math
import struct
import subprocess
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = {d["id"]: d for d in json.loads((HERE / "records.json").read_bytes())["items"]}
RULES = (
    "No repositioning. Only the space between repeated rows changes.",
    "Keep every angle as supplied or give the eight cells a common 90° turn.",
    "Allow the common turn and horizontal shifts of up to 5 nm per cell. No independent turns.",
    "Allow the common turn, individual half turns and horizontal shifts of up to 10 nm.",
    "Allow independent cardinal turns and every 5 nm shift within the 30 nm margins.",
)
UNIT = "Closed 5 nm squares. Moves [quarter turns, x, y] in integer pixels. Contact [left index, right index, y image offset, x1, y1, x2, y2], zero-based."
SCOPE = "Fixed order, 30 nm physical margins. No optical or fabrication guarantee."


@lru_cache(maxsize=3)
def read(directory, identity):
    src = (directory / f"{identity}.json").read_bytes()
    if hashlib.sha256(src).hexdigest() != ROWS[identity]["sha256"]:
        raise ValueError("Input digest mismatch")
    spec = json.loads(src)["density"][1]["array"][1]
    assert spec["shape"] == [8, 80, 80]
    fmt = {"float32": "f", "float64": "d"}[spec["dtype"]]
    raw = base64.b64decode(spec["bytes"], validate=True)
    data = struct.unpack("<51200" + fmt, raw)
    assert set(data) == {0.0, 1.0}
    assert hashlib.sha256(bytes(map(int, data))).hexdigest() == ROWS[identity]["mask"]
    return [
        [data[a : a + 80] for a in range(b, b + 6400, 80)]
        for b in range(0, 51200, 6400)
    ]


def occupied(m, step, p):
    q, dx, dy = step
    result = set()
    for i, strip in enumerate(m):
        for j, v in enumerate(strip):
            if not v:
                continue
            u, t = i, j
            for _ in range(q):
                u, t = 79 - t, u
            x, y = u + dx, t + dy
            assert 6 <= x < 74 and 6 <= y < p - 6
            result.add((x, y))
    assert result
    return result


def profiles(points):
    left, right, top, bottom = {}, {}, {}, {}
    for x, y in points:
        left[y] = min(left.get(y, 1000), x)
        right[y] = max(right.get(y, -1000), x + 1)
        top[x] = min(top.get(x, 1000), y)
        bottom[x] = max(bottom.get(x, -1000), y + 1)
    return left, right, top, bottom


def distance(a, b, normal, transverse, cap):
    # At any fixed pair of occupied strips the two facing extremes win.
    # Tangential coordinates refer to unit intervals, so their gap drops by one.
    best = cap
    bound = math.isqrt(best) + 1
    for i, x in a.items():
        for j, y in b.items():
            dt = abs(j + transverse - i)
            if dt > bound:
                continue
            dn = y + normal - x
            assert dn > 0
            d = dn * dn + max(0, dt - 1) ** 2
            best = min(best, d)
    return best


@lru_cache(maxsize=128)
def geometric(directory, identity, p, moves):
    cells = [
        occupied(m, z, p) for m, z in zip(read(directory, identity), moves, strict=True)
    ]
    bank = [profiles(b) for b in cells]
    d = 100000
    for i, (l, r, t, b) in enumerate(bank):
        d = distance(b, t, p, 0, d)
        nxt = bank[(i + 1) % 8][0]
        for offset in (0, -p, p):
            d = distance(r, nxt, 80, offset, d)
    return d, cells


def corner(points, x, y):
    return any((x - i, y - j) in points for i in (0, 1) for j in (0, 1))


def verify(d, directory=None):
    if not __debug__:
        raise SystemExit("Run without -O")
    identity, p, m = d["libraryIndex"], d["pitchNm"], d["motionIndex"]
    assert (
        all(type(x) is int for x in (identity, p, m))
        and p in range(400, 446, 5)
        and 0 <= m < 5
    )
    r = ROWS[identity]
    slot = r["timeline"][(p - 400) // 5]
    index = slot[m]
    view = r["views"][slot[0] if index is None else index]
    # The expected JSON is reconstructed from frozen records, not the incoming description.
    expected = {
        "study": "Periodic intercell clearance, 5 nm grid",
        "source": r["source"],
        "sha256": r["sha256"],
        "libraryIndex": identity,
        "requestedTargetNm": r["target"],
        "pitchNm": p,
        "motionIndex": m,
        "rule": RULES[m],
        "firstPitchNm": r["first"][m],
        "feasible": index is not None and 25 * view["sq"] >= r["target"] ** 2,
        "displayed": "Stored for illustration only"
        if index is None
        else "Calculated placement",
        "unit": UNIT,
        "witness": view,
        "scope": SCOPE,
    }
    source = dict(d)
    gap = source.pop("directGapNm")
    assert type(gap) in (float, int) and math.isclose(
        math.sqrt(view["sq"]) * 5, gap, abs_tol=1e-10, rel_tol=0
    )
    assert json.dumps(source, sort_keys=True, allow_nan=False) == json.dumps(
        expected, sort_keys=True, allow_nan=False
    )
    first = r["first"][m]
    assert expected["feasible"] == (first is not None and first <= p)
    if directory is not None:
        sq, cells = geometric(
            directory, identity, p // 5, tuple(map(tuple, view["moves"]))
        )
        i, j, dy, x, y, u, v = view["contact"]
        assert sq == (u - x) ** 2 + (v - y) ** 2 == view["sq"]
        assert corner(cells[i], x - 80 * i, y) and corner(
            cells[j], u - 80 * (i + (i != j)), v - dy
        )
        assert i == j and dy == p // 5 or j == (i + 1) % 8 and abs(dy) in (0, p // 5)
    return expected["feasible"]


def selftest(directory):
    data = subprocess.run(
        ["node", str(HERE / "test.cjs"), "--stream"], check=True, capture_output=True
    ).stdout.splitlines()
    assert len(data) == 1800
    reports = [json.loads(line) for line in data]
    assert len(
        {(r["libraryIndex"], r["pitchNm"], r["motionIndex"]) for r in reports}
    ) == len(reports)
    assert sum(verify(r, directory) for r in reports) == 1419
    for path in [
        ("pitchNm",),
        ("feasible",),
        ("motionIndex",),
        ("directGapNm",),
        ("witness", "sq"),
        ("witness", "moves", 0, 1),
        ("witness", "contact", 4),
        ("sha256",),
        ("rule",),
    ]:
        faulty = deepcopy(reports[0])
        node = faulty
        for k in path[:-1]:
            node = node[k]
        node[path[-1]] = 99999
        try:
            verify(faulty, directory)
        except (ValueError, TypeError, KeyError, AssertionError):
            continue
        raise RuntimeError(f"Mutation missed at {path}")
    print(
        f"{len(reports)} exports verified. Nine mutations rejected. Raw inputs used: {directory is not None}."
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("file", nargs="?", type=Path)
    args.add_argument("--raw", type=Path, help="Folder with numbered source files")
    args.add_argument(
        "--test", action="store_true", help="Test all exported records using Node.js"
    )
    cli = args.parse_args()
    if cli.test:
        selftest(cli.raw)
    elif cli.file:
        if cli.file.stat().st_size > 100_000:
            raise SystemExit("Unexpected size")
        result = verify(json.loads(cli.file.read_bytes()), cli.raw)
        print(
            "Valid report.",
            "Target met." if result else "Target missed.",
            "Original source checked."
            if cli.raw
            else "Compared to bundled evidence only.",
        )
    else:
        args.error("Specify a JSON export or --test")

"""Read the same original integer masks, index and dispersion table for all runs."""

import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "power"
CACHE = ROOT / "cache"
sys.path[:0] = [str(ROOT / "pitch"), str(ROOT / "optical")]
for k in (
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "OMP_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "BLIS_NUM_THREADS",
):
    os.environ[k] = "1"

import numpy as np
from optics import data
from sweep import PANEL, read_design

TARGETS = {11: (88, 24), 32: (82, 20)}
WAVES = tuple(range(450, 651, 20))


def prepare(fetch=False):
    if not __debug__:
        raise SystemExit("use Python without -O")
    if Path.cwd().resolve() != ROOT:
        raise SystemExit("run from the repository root")
    for p, url, h in [
        (
            "leaderboard.txt",
            data.SOURCE + "challenges/meta_atom_library/leaderboard.txt",
            "3ac7006b12740cb70fb4c00e99d8077166bc78b9efd51c96980762423662331f",
        ),
        (
            "tio2.csv",
            data.TIO2,
            "1936828b81e4b26fae09b91fbb20f9db8f78248bf9095f2a7652420e765f5d82",
        ),
    ]:
        path = CACHE / "optics" / p
        if not path.exists() and fetch:
            with urlopen(url, timeout=45) as f:
                buf = f.read(200_001)
            assert len(buf) <= 200_000 and data.sha(buf) == h
            path.write_bytes(buf)
        assert data.sha(path.read_bytes()) == h, path
    assert data.sha((ROOT / "pitch" / "panel.json").read_bytes()) == PANEL
    for i in [*TARGETS, 24]:
        get(i, fetch)


def get(i, fetch=False):
    paths = json.loads((ROOT / "pitch" / "panel.json").read_bytes())
    row = next(x for x in paths if x["id"] == i)
    masks = read_design(row, CACHE / "raw", fetch)
    rec = data.leaderboard()[i]
    assert data.SOURCE + rec["path"] == row["source"]
    s = json.loads((CACHE / "raw" / f"{i}.json").read_bytes())
    height = float(data.unpack(s["thickness"]).item())
    assert 0.5 <= height <= 0.7
    if i in TARGETS:
        assert row["target_px"] == TARGETS[i][1]
    return masks, height, rec


def assemble(masks, moves, p):
    out = np.zeros((640, p), dtype=np.uint8)
    for i, (q, dx, dy) in enumerate(moves):
        x, y = np.nonzero(np.rot90(masks[i], q))
        x += dx
        y += dy
        assert np.all((x >= 6) & (x < 74) & (y >= 6) & (y < p - 6))
        out[80 * i + x, y] = 1
    assert int(out.sum()) == int(masks.sum())
    return out


def save(path, obj):
    buf = (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(buf)
    print(path.relative_to(ROOT), hashlib.sha256(buf).hexdigest(), flush=True)

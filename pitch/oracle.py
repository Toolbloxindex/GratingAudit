"""Independent geometric oracle using every boundary vertex in physical space."""

import numpy as np
from scipy.spatial import cKDTree


def vertices(mask, motion, pitch, guard):
    q, dx, dy = motion
    assert 0 <= q <= 3 and all(isinstance(z, int) for z in motion)
    m = np.rot90(mask, q)
    w = m.shape[0]
    points = np.zeros((w + 1, w + 1), dtype=np.uint8)
    for i in [0, 1]:
        for j in [0, 1]:
            points[i : i + w, j : j + w] += m.astype(np.uint8)
    # Interior vertices can never be closer than the boundary of the union.
    v = np.argwhere((points > 0) & (points < 4)) + [dx, dy]
    assert np.all(v >= guard) and np.all(v <= [w - guard, pitch - guard])
    return v


def validate(masks, moves, pitch, mode, guard=6):
    """Exact squared distances across vertical and neighboring periodic copies."""
    assert len(masks) == len(moves)
    if mode == "nominal":
        assert all(m == (0, 0, 0) for m in moves)
    if mode == "pad":
        assert len(set(moves)) == 1 and moves[0] in [(0, 0, 0), (1, 0, 0)]
    if mode == "slide":
        assert all(-2 <= x <= 2 and y == 0 for q, x, y in moves)
    if mode in ("slide", "tied"):
        assert len({q % 2 for q, x, y in moves}) == 1
    assert mode in ("nominal", "pad", "slide", "tied", "free")
    w = masks.shape[1]
    bank = [vertices(m, z, pitch, guard) for m, z in zip(masks, moves)]
    edges = []
    for i, here in enumerate(bank):
        tree = cKDTree(here)
        there = bank[(i + 1) % len(bank)]

        def gap(copies, tree=tree):
            dist = tree.query(copies)[0].min()
            sq = round(float(dist * dist))
            assert abs(dist * dist - sq) < 1e-8
            return sq

        edges.append(
            [gap(here + [0, pitch])] + [gap(there + [w, k * pitch]) for k in (-1, 0, 1)]
        )
    return min(map(min, edges)), edges

"""Exact integer placement of a circular row of pixel masks.

Axis 0 is longitudinal. Axis 1 is transverse. Cells are translated after
quarter turns about their centers. Each filled pixel is a closed unit square.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isqrt
from typing import NamedTuple

import numpy as np


class Move(NamedTuple):
    q: int
    x: int
    y: int


@dataclass
class Profile:
    """Leftmost and rightmost occupied boundary at each transverse row."""

    rows: np.ndarray
    left: np.ndarray
    right: np.ndarray
    xlo: int
    xhi: int
    ylo: int
    yhi: int
    vertical2: int


def profile(m, p, f):
    x, y = m.nonzero()
    w = m.shape[0]
    rows = np.unique(y)
    cols = np.unique(x)
    left = np.argmax(m, axis=0)[rows]
    right = (w - np.argmax(m[::-1], axis=0))[rows]
    bottom = np.argmax(m, axis=1)[cols]
    top = (w - np.argmax(m[:, ::-1], axis=1))[cols]
    dx = np.maximum(0, np.abs(cols[:, None] - cols) - 1)
    dy = p + bottom - top[:, None]
    return Profile(
        rows,
        left,
        right,
        int(f - x.min()),
        int(w - f - x.max() - 1),
        int(f - y.min()),
        int(p - f - y.max() - 1),
        int((dx * dx + dy * dy).min()),
    )


def ceil_rise(g2, p):
    """gap needed in x for each difference between starting y coordinates."""
    rises = []
    for r in range(p):
        vertical = max(0, min(r, p - r) - 1)
        n = g2 - vertical * vertical
        rises.append(1 + isqrt(n - 1) if n > 0 else -1_000_000)
    return np.array(rises, dtype=np.int64)


def edge(a, b, w, p, rises):
    """Minimum (x_B - x_A) by (y_B - y_A) mod p for one orientation pair."""
    # A and B are in disjoint x windows so only the facing extrema matter.
    # Maximize the obstruction for each vertical difference, then displace B.
    lut = np.full(p, -1_000_000, dtype=np.int64)
    np.maximum.at(lut, (a.rows[:, None] - b.rows) % p, a.right[:, None] - b.left - w)
    r = np.arange(p)
    return np.max(lut[:, None] + rises[(r[:, None] - r) % p], axis=0)


class Case:
    def __init__(self, masks, p, f=6):
        w = masks.shape[1]
        if (
            masks.ndim != 3
            or masks.shape[2] != w
            or len(masks) < 2
            or not (0 <= f < w / 2 and w <= p < 10_000)
        ):
            raise ValueError("use at least two square cells and p >= side")
        if not np.all(np.any(masks, axis=(1, 2))):
            raise ValueError("empty mask")
        self.profiles = [
            [profile(np.rot90(m, q), p, f) for q in range(4)] for m in masks
        ]
        self.w, self.p, self.n = w, p, len(masks)
        self.fixed = all(
            z.xlo <= 0 <= z.xhi and z.ylo <= 0 <= z.yhi
            for a in self.profiles
            for z in a
        )

    def self_bound(self, common=True):
        return max(
            min(max(a[q].vertical2 for q in qs) for a in self.profiles)
            for qs in ([(0, 2), (1, 3)] if common else [range(4)])
        )

    def solve(self, g, mode):
        if g <= 0:
            raise ValueError("positive gap required")
        return self.solve_squared(g * g, mode)

    def solve_squared(self, g2, mode):
        """Return one valid ordered list of moves, or None if none exist."""
        if mode not in ("nominal", "pad", "slide", "tied", "free") or not (
            0 < g2 <= self.w * self.w
        ):
            raise ValueError("unrecognized mode or invalid gap")
        if not self.fixed:
            raise ValueError("inputs must already meet the common guard")
        if mode == "free":
            sets = [(0, 1, 2, 3)]
        elif mode == "tied" or mode == "slide":
            sets = [(0, 2), (1, 3)]
        elif mode == "pad":
            sets = [(0,), (1,)]
        else:
            sets = [(0,)]
        for qs in sets:
            path = self._cycle(g2, qs, mode)
            if path is not None:
                return path
        return None

    def _cycle(self, g2, qs, mode):
        # Uniform displacements are immaterial and can be set to zero.
        domains = []
        for a in self.profiles:
            curr = []
            for q in qs:
                z = a[q]
                if z.vertical2 < g2:
                    continue
                if mode in ("nominal", "pad"):
                    curr.append((q, 0, 0, 0))
                elif mode == "slide":
                    curr.append((q, 0, max(-2, z.xlo), min(2, z.xhi)))
                else:
                    curr.extend((q, y, z.xlo, z.xhi) for y in range(z.ylo, z.yhi + 1))
            if not curr:
                return None
            domains.append(np.asarray(curr, dtype=np.int64).T)
        # Anchor the cycle at the layer with fewest full placements.
        k = min(range(self.n), key=lambda i: sum(domains[i][3] - domains[i][2] + 1))
        d = domains[k:] + domains[:k]
        prof = self.profiles[k:] + self.profiles[:k]
        rises = ceil_rise(g2, self.p)
        costs = []
        for i in range(self.n):
            j = (i + 1) % self.n
            lookup = np.zeros((4, 4, self.p), dtype=np.int64)
            for s in np.unique(d[i][0]):
                for t in np.unique(d[j][0]):
                    lookup[s, t] = edge(prof[i][s], prof[j][t], self.w, self.p, rises)
            costs.append(
                lookup[d[i][0][:, None], d[j][0], (d[j][1] - d[i][1][:, None]) % self.p]
            )

        # For a fixed starting placement the minimum feasible x dominates
        # all larger feasible x at the same (orientation,y). Reachable x
        # positions always form an upper interval in their allowed window.
        dead = 1_000_000_000
        for start, (q, y, lo, hi) in enumerate(d[0].T):
            x0 = lo
            while x0 <= hi:
                prev = np.full(d[0].shape[1], dead, dtype=np.int64)
                prev[start] = x0
                back = []
                for i in range(1, self.n):
                    bounds = prev[:, None] + costs[i - 1]
                    which = np.argmin(bounds, axis=0)
                    here = np.maximum(d[i][2], np.min(bounds, axis=0))
                    here[here > d[i][3]] = dead
                    if np.all(here == dead):
                        break
                    back.append((which, here))
                    prev = here
                else:
                    closing = prev + costs[-1][:, start]
                    index = int(np.argmin(closing))
                    need = closing[index]
                    if need <= x0:
                        out = [Move(int(q), int(x0), int(y))]
                        rev = []
                        for i in reversed(range(1, self.n)):
                            pred, x = back[i - 1]
                            rev.append(
                                Move(
                                    int(d[i][0, index]),
                                    int(x[index]),
                                    int(d[i][1, index]),
                                )
                            )
                            index = int(pred[index])
                        out.extend(reversed(rev))
                        return out[-k:] + out[:-k] if k else out
                    # Minimum required closing x cannot decrease with x0.
                    # All starts below this new lower bound are impossible.
                    x0 = need
                    continue
                # A nonclosing path already died. Larger starts cannot help.
                break
        return None

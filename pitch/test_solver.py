"""Small independent exhaustive controls in pixel space, no threshold search."""

import itertools
import unittest

import numpy as np
from oracle import validate
from solver import Case, Move


def brute(ms, p, g, f, mode):
    w = ms.shape[1]
    turns = {
        "nominal": (0,),
        "pad": (0, 1),
        "slide": range(4),
        "tied": range(4),
        "free": range(4),
    }
    # Full Cartesian enumeration of orientations and legal translations.
    possibilities = []
    for m in ms:
        layer = []
        for q in turns[mode]:
            a = np.argwhere(np.rot90(m, q))
            lo = np.array([f, f]) - a.min(axis=0)
            hi = np.array([w, p]) - f - 1 - a.max(axis=0)
            for x, y in itertools.product(
                range(lo[0], hi[0] + 1), range(lo[1], hi[1] + 1)
            ):
                if mode in ("nominal", "pad") and (x or y):
                    continue
                if mode == "slide" and (abs(x) > 2 or y):
                    continue
                layer.append((Move(q, int(x), int(y)), a + [x, y]))
        possibilities.append(layer)

    def within(a, b):
        d = np.maximum(np.abs(a[:, None, :] - b) - 1, 0)
        return bool(np.all((d * d).sum(axis=2) >= g * g))

    links = []
    for i, layer in enumerate(possibilities):
        nxt = possibilities[(i + 1) % len(ms)]
        links.append(np.zeros((len(layer), len(nxt)), bool))
        for u, (a, aa) in enumerate(layer):
            if not within(aa, aa + [0, p]):
                continue
            for v, (b, bb) in enumerate(nxt):
                if mode == "pad" and a.q != b.q:
                    continue
                if mode in ("slide", "tied") and a.q % 2 != b.q % 2:
                    continue
                links[-1][u, v] = all(within(aa, bb + [w, k * p]) for k in (-1, 0, 1))
    for idx in itertools.product(*(range(len(z)) for z in possibilities)):
        if all(e[idx[i], idx[(i + 1) % len(idx)]] for i, e in enumerate(links)):
            return True
    return False


class Small(unittest.TestCase):
    def test_strip(self):
        a = np.zeros((3, 8, 8), bool)
        a[:, 1:7, 1:7] = True
        self.assertIsNone(Case(a, 8, 1).solve(3, "free"))
        self.assertIsNone(Case(a, 11, 1).solve(3, "nominal"))
        self.assertIsNotNone(Case(a, 8, 1).solve(2, "nominal"))

    def test_padding(self):
        a = np.zeros((3, 8, 8), bool)
        a[:, 2:6, 1:7] = True
        self.assertIsNone(Case(a, 9, 1).solve(4, "nominal"))
        moves = Case(a, 10, 1).solve(4, "nominal")
        self.assertEqual(validate(a, moves, 10, "nominal", 1)[0], 16)
        self.assertIsNone(Case(a.transpose(0, 2, 1), 10, 1).solve(4, "nominal"))

    def test_small(self):
        rng = np.random.default_rng(907132)
        outcomes = set()
        for i in range(32):
            w = 5 + i % 2
            p = w + (i // 2) % 3
            f = 1
            g = 2 + i % 3
            masks = np.zeros((3, w, w), bool)
            for m in masks:
                inner = m[f:-f, f:-f]
                inner[:] = rng.random(inner.shape) < 0.50
                inner[rng.integers(len(inner)), rng.integers(len(inner))] = 1
            c = Case(masks, p, f)
            for mode in ("nominal", "pad", "slide", "tied", "free"):
                with self.subTest(i=i, p=p, g=g, mode=mode):
                    moves = c.solve(g, mode)
                    okay = brute(masks, p, g, f, mode)
                    self.assertEqual(okay, moves is not None)
                    outcomes.add((mode, okay))
                    if moves:
                        self.assertGreaterEqual(
                            validate(masks, moves, p, mode, f)[0], g * g
                        )
        self.assertEqual(len(outcomes), 10)


if __name__ == "__main__":
    unittest.main()

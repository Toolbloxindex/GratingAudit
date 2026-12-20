# Exact intercell clearance certificates

This is a stand-alone check for the 400 nm pitch case. **The quantity proved here is the distance between occupied squares in different cells.** The leaderboard's local solid width and local void spacing are separate image measurements. The assembled periodic image measurement can even give different pass/fail decisions at two placements with the very same optimal intercell distance.

## Replay

Python 3.10+ and its standard library suffice for every proof. No optimizer, JavaScript runtime, numerical library or network access is needed for verification. Run Python without `-O`, since the checker uses assertions. Tested on Python 3.12.14.

Supply the 42 unmodified solution files as `raw/0.json` through `raw/41.json`, with zero-based numbering from the [pinned public list](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library/leaderboard.txt). They are not redistributed here. The exact URLs, byte lengths and SHA-256 digests are recorded in `source.csv`. The optional online preparation step is

```sh
python -B fetch.py
```

After obtaining the data, run these offline checks. Each command also accepts `--raw DIR` to use an existing directory of numbered files. All scripts resolve the proof ledger and manifest relative to their own directory.

```sh
python -B verify.py
python -B test_verify.py
python -B examples.py
```

The expected result is 84 verified bounds, 72 on 36 distinct binary designs and 12 on six separately thresholded designs. The negative controls must reject eight corrupted claims. Example output is given in `verified.log`, `test.log` and `examples.log`. Timings vary. A digest mismatch or assertion failure invalidates the run.

For a separate optional comparison with the image test, use an environment with [Imageruler](https://github.com/NanoComp/imageruler) 0.3.0, NumPy and OpenCV and run

```sh
python -B examples.py --images
```

This last step reproduces `images.log`. It does not enter the proof. Other image library versions can give different measurements.

## Geometric model

Each cell is an 80 by 80 array of 5 nm pixels. Positive material is the union of closed unit squares at occupied indices. The sources are eight cells in file order, repeated on a 640 by 80 pixel rectangular lattice. Use the first array coordinate as x. Each cell has the same transform in every repeat. Every occupied square must stay inside [6,74] by [6,74] in its own 80 by 80 box. This is a fixed 30 nm margin on each side. All legal placements therefore have at least 60 nm clear distance to other cells. There is no 60 nm intercell defect in this model.

A pose is `[q,dx,dy]` with q applications of `(x,y) -> (79-y,x)` to the pixel indices followed by a translation in the fixed axes. The two classes in each line of `proofs.jsonl` are

- `all` allows a common choice of quarter-turn parity and independent half-turns.
- `independent` allows all four cardinal orientations independently per cell.

Both preserve shape, order, pitch and margins. Neither requires that an originally centered reflection axis remain centered in its cell. Neither asserts that the [benchmark rotation selector](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py#L177-L230) chose this pose. Scores, fields and fabrication yield are outside the claim.

The proof metric is the least separation between different cells including each cell's vertical copy. Within-cell distances and widths play no part. The reported exact optimum is `5 sqrt(D)` nm. Equality is allowed. All lower witnesses have integer translations. The upper bounds apply to **arbitrary real translations** with the same shape and margins. For this snapshot no subpixel shift can improve either optimum on any row. This is an instance result.

Rows 1 through 6 contain fractional densities. Their proof applies only to the derived masks with density strictly above 0.5, as in the [public length measurement](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/src/invrs_leaderboard/utils.py#L242-L257). Their optical densities have not been treated as binary. The other 36 masks are directly binary. Rows 0, 24 and 27 are development examples.

## Why this proves optimality

1. **Lower bound.** The checker verifies each `poses` witness and its margins. For lower-corner differences x,y, the exact squared square-to-square gap is `max(0,abs(x)-1)^2 + max(0,abs(y)-1)^2`. It tests direct pixel pairs with the next cell, including the closing edge and nearest transverse copies, and the same cell one transverse period away. Pixels are skipped only when the primary gap to even the closest guard-allowed pixel already exceeds the candidate. A two-pitch separation in either axis leaves at least 92 pixels, beyond every candidate here. The minimum must equal D.
2. **Self-copy obstructions.** Each `vertical` record is `[i,q,x,y,u,v]`. These are two occupied pixels in orientation q of cell i. Even after translation the distance from the first to the second displaced by one y period is at most `sqrt(D)`. This removes that orientation from any hypothetical strict improvement.
3. **Adjacent obstructions.** A `blocks` record `[i,q,r,cert]` rules out the adjacency i in orientation q followed by i+1 modulo eight in orientation r. Each certificate segment `[left,right,x,y,u,v,copy]` supplies one actual pixel per cell and an integer transverse copy. The segments cover every possible relative y translation, without gaps. Grant the first cell its leftmost legal position and the second its rightmost, which maximizes the horizontal separation for every such pair. The checker verifies the same pair at both ends of each segment. For a fixed copy the squared vertical contribution is convex in y, so its maximum is at an endpoint. Smaller horizontal separation can only tighten the obstruction. The argument includes every real relative displacement. The square-corner distances and interval endpoints all use exact integer arithmetic.
4. **Coverage.** The verifier enumerates every surviving orientation tuple consistent with the class. Each must contain a blocked edge. Thus no strict improvement is possible. The checker never imports a search routine or trusts an optimizer status. Vertical witnesses alone settle 33 of 36 binary common-parity cases and 28 of 36 independently rotated cases.

## Two limits of the claim

Row 26 shows why a clearance certificate and an image-rule pass are different. In variant A use the stored orientations and translate cells 6 and 7 by +12 and −4 pixels in y. In variant B also move cell 5 by (+4,+5). The physical bottleneck is at cells 6 and 7 in both. The assembled Imageruler spacing changes from 80 to 75 nm. Both have the exact optimum of 5√200 nm, about 70.711 nm. At a hypothetical downstream 80 nm physical gap requirement both fail. The assembled image test passes A and fails B. The [Imageruler method](https://github.com/NanoComp/imageruler#readme) uses morphological opening and ignores some edge violations, so it need not equal a nearest boundary distance.

The fixed order also matters. Simply swapping cells 5 and 6 of the original row, with all orientations and offsets unchanged, raises the physical gap to 95 nm. The periodic image gives 85 nm width and 95 nm spacing. Swapping 1 and 6 instead gives 5√500 nm. These are geometry examples outside the proved order. Their optical responses are unknown.

The source is one collection of related designs. These calculations do not estimate the prevalence of spacing problems in other libraries. No claim is made for alternative angles, changed shapes, pitch changes, staggered repetitions, independently transformed copies, etch bias or imaged device performance.


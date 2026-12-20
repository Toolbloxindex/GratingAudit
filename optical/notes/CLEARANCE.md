# Exact spacing on a periodic row

## Scope

A library has eight fixed 400 nm square cells in a row. The row repeats in both in-plane directions, with periods 3,200 nm and 400 nm. Each cell has 80 × 80 binary pixels. One occupied pixel denotes a closed square of side 5 nm. Every transformed cell must keep a 30 nm empty frame on each side.

**The [default per-cell target](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py#L375-L447) is 60 nm. Every gap between distinct cells meets or exceeds it.** A 30 nm empty frame on each side guarantees this distance. Individual files can request different local feature sizes. Widths and gaps within a cell still need separate checks.

## Three different measurements

1. **Declared targets.** The density [type definition](https://github.com/invrs-io/totypes/blob/main/src/totypes/types.py#L134-L154) describes desired minimum solid width and minimum spacing between solid features. These are inputs to an optimizer. The [library constructor](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/component.py#L260-L280) uses nonperiodic feature dimensions on each of eight cells. All 42 source arrays specify two nonperiodic axes, a fixed six-pixel void frame, and width and spacing in pixels. The two targets coincide in these files. Twelve specify 45 nm, one 50 nm, fifteen 60 nm, six 80 nm, five 100 nm and three 120 nm.
2. **Reported dimensions.** The [evaluator](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/src/invrs_leaderboard/utils.py#L244-L259) thresholds each cell strictly above half density and applies imageruler with the stored periodic flags. It reports the smallest solid and void dimensions separately. All 36 binary layouts meet their own local targets. Six other files have fractional pixels. Their reported thresholded width falls below their target. They were excluded from binary geometric optimization. The optical model separately simulates each element in a periodic square.
3. **Assembly checks.** A downstream engineer may require the same spacing between distinct cells. This extra check uses the exact Euclidean distance defined below. Separately, we also run imageruler on a complete row with both axes periodic. A morphology-based void measurement and nearest edge distance can differ. For instance, row 31 reaches 80 nm periodic imageruler spacing after a common turn, but its direct gap is 74.330 nm.

The 33 held binary layouts include 13 declaring more than the guaranteed 60 nm spacing. Only row 21 meets the corresponding direct spacing in the supplied arrangement. Keeping the same order, a common turn or centering does not increase that count. Integer shifts and half-turns additionally recover rows 15, 31 and 36 in the supplied orientation class. Nine cannot meet the extra rule even allowing all independent quarter-turns. Eight are blocked by a periodic self-copy. Row 26 needs a neighboring pair to certify the remaining obstruction. Counting joint width and spacing by periodic imageruler instead gives 1/13 for the stored masks, 3/13 for either common orientation and 4/13 on the chosen maximum-gap witnesses. These are exploratory counts. The earlier prespecified 14-mask subgroup used a different cutoff, a measured local minimum of at least 70 nm.

The preceding recovery counts start from index zero, the order and orientation supplied in each file. The optical evaluator can select a different initial orientation index. An [index](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py#L199-L265) encodes which of the first seven cells turn by 90°, starting with the least significant bit. The final cell sets the reference. The calculator accepts these indices. The optional [source mirror parameters](https://github.com/invrs-io/totypes/blob/main/src/totypes/symmetry.py#L48-L55) define a centered symmetry of the seed. The first O3f precondition failed because the stored binary masks have different actual reflection axes across their elements. This is compatible with a [per-element rotation](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py#L235-L267) following optimization. The follow-up separates the observed centered mirrors from the literal seed axes. Here the primary constraints on movement are geometry, pitch, cell order and the empty margin.

A direct distance proof cannot rule out every different metric. The independent reviewer supplied two placements of row 26 whose direct optimum is exactly the same. In the first, shift zero-based cells 6 and 7 by +12 and −4 pixels along y, respectively. In the second, also shift cell 5 by +4 pixels in x and +5 in y. Both attain the same 70.711 nm clearance. Periodic imageruler gives 85 nm width in both but 80 nm spacing in the first and 75 nm in the second. [Recomputed geometry](../runs/Optics/O3_counterexample.json).

## The optimization

The objective is the shortest Euclidean distance between material in distinct cells, including periodic copies. The optimization maximizes that distance. The cell order, pitch, raster and occupied area are fixed. The primary class permits any integer translation inside the guard, an independent half-turn per cell, and a common quarter-turn of the eight cell contents. These moves preserve the isolated-cell power calculation for normal circular input and isotropic square-lattice media. A second, more permissive class allows independent quarter-turns, which can change that local response.

## Why this has an exact finite solution

Work in pixel coordinates with pitch \(P=80\) and frame \(F=6\). A closest pair of points between two closed, axis-aligned unit squares with integer vertices can be chosen at corners. In each dimension either their intervals are disjoint, in which case the closest endpoints are integral, or the intervals overlap, in which case they share an integral endpoint. Consequently all squared clearances are integers.

A cell repeats one pitch above itself. Even one occupied square guarantees a self-copy gap no larger than \(P-1\). Non-neighboring columns are more than one pitch apart between their nearest possible occupied squares. It therefore suffices to check a cell against its own next vertical copy and the adjacent column with its vertical repeats.

For each allowed orientation let \(V_i\) be the distance from cell \(i\) to its own next vertical copy. Translation cannot change this distance. A half-turn interchanges the signs of both axes without changing the distance between the two copies. For the primary class, an upper bound is

\[
 \max_{q\in\{0,1\}} \min_i V_i(q).
\]

Allowing unrelated quarter-turns gives the more permissive bound \(\min_i\max_q V_i(q)\). These certify eight of the nine larger shortfalls in the high-feature subgroup before any coupled placement search.

For neighboring orientations \(A,B\), let \(r_A(y)\) be the rightmost occupied corner at vertical coordinate \(y\) and \(\ell_B(v)\) the leftmost occupied corner at \(v\). Empty rows do not participate. Define

\[
 L(d)=\max_{y-v\equiv d\pmod P}\{r_A(y)-\ell_B(v)\}.
\]

Suppose the two horizontal displacements are \(x_A,x_B\) and the difference in their vertical displacements is \(s=y_B-y_A\). Let \(w(d,s)\) be the shortest unsigned distance from \(d\) to \(s\) modulo \(P\). The guard puts B strictly to the right of A. For a required squared gap \(t\), the pair is legal exactly when

\[
 x_B-x_A \ge
 \max_{d:\, w(d,s)^2<t}
 \left[L(d)+\left\lceil\sqrt{t-w(d,s)^2}\right\rceil-P\right].
\]

The right side depends on the discrete orientations and vertical offsets alone. Every horizontal coordinate also has an integer interval determined by the guard.

To test a target, reject orientations with \(V_i^2<t\). Anchor a cell with fewest legal placements and try each complete start. In the next cell retain the smallest reachable \(x\) for each pair of orientation and vertical offset. No discarded larger \(x\) can improve a later constraint, since the incoming restriction on the following cell is a lower bound increasing in its predecessor's \(x\). Carry one predecessor per surviving state and check the final adjacency against the fixed start. Every feasible cycle has a tried start, and the dominance argument preserves a feasible closing edge. This decides feasibility without enumerating the full product of eight pose sets. Integer binary search over the squared gap returns the maximum. Backtrack for a concrete witness.

The returned witness is one maximizing arrangement. Minimizing displacement among all exact maxima would be a different problem. The JavaScript version makes a secondary local pass to reduce movement while preserving the optimum.

## Reading and checking a saved placement

The local calculator reports the limiting corner pair for the selected layout and the attained squared distance \(t\) in pixel units. For an optimized layout it also tests why \(t+1\) cannot be attained. The common-turn model has two allowed orientation classes. Both must be ruled out. The independent-turn model uses a single class containing all four orientations at every cell.

- A **self** bound gives a cell whose next periodic copy lies within the reported distance for every allowed orientation, including all translations.
- An **edge** bound excludes an adjacent pair. First discard orientations that cannot improve the self-copy bound. Move the left member to the far left and the right member to the far right. These displacements maximize every horizontal separation for this pair in isolation. If no legal difference in their vertical positions and no surviving orientation allows a greater gap, the entire row cannot improve.
- A **cycle** check applies when neither simpler argument resolves the target. It examines an entire sequence of legal placements around the periodic boundary.

The original and common-turn buttons are direct measurements. Their reports establish the chosen gap without an optimality claim. The other two buttons export a witness and the relevant upper-bound checks. Positions refer to rotations and displacements of the original file. Exported cell numbers in movement instructions start at one. Witness and proof indices start at zero. If the browser supports the standard integrity digest, the report also identifies the original binary array by SHA-256.

To check a saved plan without network access, run one of these commands from the study directory. The Python verifier uses the standard library only.

    python -m optics.plan_verify placement-tied.json --source original.json
    python -m optics.plan_verify placement-free.json --example 1

Use example 0 for the synthetic movable case and 1 for the fixed limit. Supply the actual matching source. The tool checks the integer raster, orientation class, empty frame, cell order, claimed nearest corners and relevant upper bounds independently. A large arbitrary cycle may exceed the explicit work guard. In that case the verifier stops without certifying a maximum. The proof covers only integer 5 nm displacements.

## Independent checks

- The Python implementation in [placement2d.py](../optics/placement2d.py) checks 24 small cases against independent exhaustive enumeration. [o3c.py](../optics/o3c.py) checks 108 full-scale random pairs against dense pixel-square distance tests and every final witness against a corner kd-tree.
- [o3d.py](../optics/o3d.py) tries a weaker upper bound that lets each neighboring pair choose its own optimal lateral extremes. If that relaxation cannot exceed the measured solution, one pair suffices as an independent certificate. This independent relaxation certified both optima across all 33 held binary designs.
- [The browser engine](../exhibit/clearance-engine.js) separately implements integer dynamic programming. Its JavaScript tests compare both optimum gaps to the Python record. Both maxima matched on all 36 binary layouts. The two solvers can choose different equal-gap placements.
- The initial one-dimensional placement rule failed its prespecified periodic imageruler improvement criterion. Later increases in exact intercell clearance cannot reverse that result, because imageruler can be limited by an internal void or solid feature.

All counts are finite comparisons in a published collection from one contributor. They do not measure across-laboratory manufacturing yield. The solver does not cover arbitrary rotations, continuous positions, changed cell order, redesigned contours, material deformation or lateral scaling.

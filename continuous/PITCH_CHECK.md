# Supplementary pitch certificates

Keep `verify_pitch.py` and `pitch_proofs.jsonl` next to `verify.py` and `source.csv` in the continuous certificate folder. Use the same 42 numbered source files. The six fractional designs are skipped. To verify all 1,440 decisions offline, run

```sh
python -B verify_pitch.py --raw raw
```

The output columns give the first feasible transverse pitch in nanometres for each original binary row. `none` means impossible at all ten heights in this test, from 400 through 445 nm in 5 nm increments. The longitudinal pitch is 400 nm. The rule is a minimum physical intercell distance equal to the original file's spacing parameter. This extension uses the same fixed order, repeated copies, closed squares and 30 nm margins as the 400 nm check. Equality with the target passes. A change of transverse pitch can change optical behavior.

Every accepted first height has a direct legal integer placement. Every rejection has a strict obstruction at the greatest failing height. Increasing the height never decreases a separation for an unchanged legal placement. The same row's geometry stays fixed, and each nonzero transverse image moves farther away. The top margin only grows. This proves all intermediate decisions without requiring the original optimizer.

- **pad** permits the supplied orientations or a common 90-degree switch, no relative movement.
- **slide** permits common quarter-turn parity, separate half turns and at most ±2 pixels of horizontal motion per cell, without relative transverse displacement.
- **tied** permits the same orientations as slide and all translations retaining the margins.
- **free** permits independently chosen cardinal turns and all translations retaining the margins.

The `slide` lower witness already attains the earliest height that `tied` can possibly reach. The negative `slide` certificates deliberately reject the larger tied class with arbitrary real translations. Thus slide and tied have identical first heights on this finite collection. The free class also has upper obstructions valid for real translations. These conclusions concern ten discrete pitch values. They say nothing about intermediate real-valued pitches or better optical performance.

In `pitch_proofs.jsonl`, `target_px` is the spacing parameter in 5 nm pixels and `first_px` is the first accepted transverse period in pixels. The two obstruction record formats follow the [400 nm certificate](README.md). A material pair obstructs a threshold only if its distance is **strictly below** that threshold. For pad the relative displacement interval is the singleton zero. For slide and free the endpoints are obtained from all legal positions in an 80 by H pixel tile. Each fixed material pair and fixed transverse image supplies a convex squared-distance bound across its entire reported interval.

The expected outcome is 272, 302, 302 and 303 passes respectively out of 360 layout-height pairs per class. For row 25, free permits 415 nm versus 420 nm for slide and tied. It is the only decision that distinguishes free from tied across the entire matrix. The [example transcript](pitch_verified.log) includes all 36 rows.

## Simpler controls after seeing the sweep

These exploratory comparisons challenge the practical need for independent half turns and ±10 nm x offsets. Replay with

```sh
python -B control_pitch.py --raw raw
```

Append `--witnesses` for the attaining placements. The [transcript](pitch_baseline.log) includes all 36 earliest heights and the nine recovery counts. The program also checks 60 synthetic cycles against full enumeration. Fourteen are sensitive to omission of the closing edge.

| Method | Common rotation options | Separate half turns | Allowed x per cell | Recovered by 445 nm out of 9 |
|---|---|---|---|---:|
| pad | 0°, 90° | no | zero | 4 |
| pad4 | all cardinal | no | zero | 5 |
| flip | 0°, 90° | yes | zero | 5 |
| straight1 | 0°, 90° | no | ±5 nm | 7 |
| straight2 | 0°, 90° | no | ±10 nm | 7 |
| straight4 | all cardinal | no | ±10 nm | 7 |
| one | 0°, 90° | yes | ±5 nm | 7 |
| two | 0°, 90° | yes | ±10 nm | 8 |

Offsets are integer 5 nm steps clipped to the guard bounds. All controls share one y displacement. The arm called two is slide. The global 180° and 270° options are worth checking because rotating each shape keeps source order fixed, unlike a rotation of the entire grating. Straight1 already recovers all except 11 and 40. Only row 11 benefits from combining independent half turns and the extra x range in this panel. Row 40 is impossible even with arbitrary real translations and cardinal rotations at the tested heights.

The controls use a separate direct calculation of the least necessary height. For two fixed rows of material pixels, use the rightmost occupied pixel of the left cell and the leftmost occupied pixel of its right neighbor. Their separation along x is h pixel units after removing one pixel for square extent. Let T be the squared distance target. If h² is below T the required integer row-index separation is w = 1 + ceil(√(T − h²)). A raw row-index difference d in absolute value below w is unfixable by increasing height, since the same-row image still violates the rule. Otherwise the transverse repeat requires height at least d + w. Take the largest requirement over row pairs. Vertical self copies yield analogous lower bounds using each column's extremes.

For every allowed starting pose, propagate the smallest possible maximum required height to each following pose and include the closing edge. Each state needs only orientation and horizontal displacement, so this is a small finite calculation. The checker verifies the recovered pad and slide values against the independent pitch ledger and directly tests every nontrivial returned pose. The result is a geometric control with no prediction of relative or absolute optical efficiency.


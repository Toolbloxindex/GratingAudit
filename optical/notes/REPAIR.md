# Least-change spacing repairs

The [O11 protocol](../runs/Optics/O11.md) applies to three public masks selected because their supplied arrangement misses an additional 80 nm intercell clearance rule and shifts can satisfy it. The 60 nm nominal guarantee still follows from the original pair of 30 nm guards. The source evaluator uses isolated cells. The extra 80 nm rule is an assumed downstream application decision, separate from the source evaluation and from any physical manufacturing guarantee.

## What changes in the layout?

Each mask contains eight fixed shapes. The algorithm may rotate all eight by a quarter turn, apply optional half turns to any subset and translate each shape by integer multiples of 5 nm. Every shape stays in its cell with the original guard. Cell pitch, order, area and contour stay fixed. These operations preserve the mathematical isolated-cell score at normal circular incidence. They can change the coupled diffraction response.

Two area policies have different uses. One charges every changed binary pixel against the original. The other treats the two common orientations as available starting templates. It charges only the additional changes after the chosen template. Neither is a prediction of optical degradation. Because occupied area is constant, half the binary disagreement count equals the number of occupied pixels displaced to previously empty sites. A separate inexpensive objective minimizes the number of altered arrays, then total movement in pixels, then optional half turns, then lexicographic moves.

The table reports the supplied index zero and the second area policy. Percentages use original occupied area as the denominator, after adopting the chosen common template. The nominal direct spacing and the separate periodic morphology check must both reach 80 nm.

| Public row | Best common template for area | Smallest occupied area displaced | Minimum-cell and translation control | Width / spacing by periodic imageruler, nm |
| ---: | --- | ---: | ---: | ---: |
| 15 | Supplied | 186 of 14,430, or 1.29% | 5.63% | 85 / 80 |
| 31 | Quarter turn | 82 of 13,350, or 0.61% | 5.06% | 85 / 85 |
| 36 | Quarter turn | 128 of 13,594, or 0.94% | 0.94% | 85 / 80 |

With the templates available, x shifts and half turns alone attain all three area minima. On row 15 an x shift of −15 nm on cell 6 displaces 186 occupied pixels. A half turn on that same cell avoids translation yet displaces 812. On row 31, shift cell 6 by −5 nm and half-turn cell 7 after the common rotation. On row 36 only a +10 nm x shift of cell 7 is needed after the common rotation. Cell indices are zero-based. Each area-minimizing adjustment changes at most two arrays after the common turn. Both methods agree on row 36.

Charging the common rotation changes the problem substantially. Relative to the full supplied frame, the best two-axis repairs change 372, 2,996 and 3,372 binary pixels. The corresponding x-only costs are 372, 3,052 and 3,444. The additional y freedom saves at most 2.10% of changed pixels. It falls well below the specified 10% threshold. For row 31 the additional cost of increasing the direct requirement is modest. With a free common switch, moving 82, 140 or 198 occupied pixels reaches direct clearance of at least 80, 85 or 90 nm, respectively. The other two rows have an 80 nm ceiling. [All placements, costs and independent witnesses](../runs/Optics/O11_zero.json).

## Why the area optimum is exact here

For each angle and y offset of a shape, retain every legal x position. Its additive binary cost comes from the translation overlap with its reference array, evaluated by FFT convolution and rounded to the integer count. The code checks the rounding residual and counts changed pixels again directly for every returned witness. At a fixed squared distance threshold, a neighboring pair can be legal only if the right placement has sufficient x displacement relative to the left one. The [clearance derivation](CLEARANCE.md) gives that lower bound from integer corner spans, including the vertical periodic copies.

For a fixed pose of the next cell and any angle and y group of its predecessor, the legal predecessor x positions form a prefix. A running minimum within each prefix supplies the least-cost transition. The algorithm tries every pose of a small anchor, records minimum costs all around the cycle and checks the final edge back into that anchor. At equal primary cost, lexicographic ordering of the selected partial sequence is retained in the original cell order. Appending identical later entries preserves that ordering.

For a second bound, start with the sum of independent allowed cell costs. A single edge may force an extra amount above its two endpoint costs. Sum these increments only on vertex-disjoint edges, maximizing over such matchings. The result is a lower bound since no cell is charged twice. Equality of that bound for a fixed common orientation and the directly verified witness independently closes that orientation. The complete dynamic program also works where this simpler lower bound is loose.

The implementation agreed with 864 exhaustive cost and tie checks on 24 small arrays. It also checked the pixel cost of all 4,768 poses of six sampled real elements directly. To repeat from a fresh study copy, run `python -m optics.o11 zero` after obtaining the public masks. The [independent cost tests](../optics/check_minimum_edit.py) use direct occupied-square distances. No optical field is evaluated here.

## Which template does local selection choose?

Under the same 293-mode, eleven-wavelength FMMAX settings used to reproduce the isolated score, rows 15, 31 and 36 all selected index zero. Their maximum absolute errors across the three posted metrics were 0.000927, 0.000771 and 0.000889. The closest alternative on row 36 trails in mean relative efficiency by 0.000176. These are the selected local indices for this replay. The broader direct-spacing counts are insensitive to the index. The fourth repairable case, row 21, already clears the target at every index and its optical fields were kept aside. The [O3g result](../runs/Optics/O3g_score.json) and [O11 cross-check](../runs/Optics/O11_selected.json) preserve the optical choices separately from the geometry.

Before inspecting the coupled fields, the [comparison plan](../runs/Optics/O12.md) specified both edits on the same starting template. The x-only and two-axis policies return identical masks for these examples. Row 36 also returns the same mask for both objectives. Only rows 15 and 31 supply distinct optical comparisons. Both still require a test beyond the selected process settings before design use.


## Four-color screen of coupled power

The screen uses both circular inputs and four wavelengths, 450, 550, 630 and 650 nm. For each edit, define damage as the root mean square change in absolute +1 power across the eight inputs relative to the designated unedited template. A small change is desirable only when preserving that response is the goal. The unedited template meets the 60 nm shared guard constraint while missing the additional 80 nm direct requirement.

| Row and edit | Template | Direct gap in nm | Whole-row width / spacing in nm | Changed pixels from template / supplied | Damage at 385 / 615 modes in percentage points |
| --- | --- | ---: | --- | --- | --- |
| 15, area | Supplied | 80.00 | 85 / 80 | 372 / 372 | 0.666 / 0.624 |
| 15, movement | Supplied | 80.00 | 85 / 80 | 1,624 / 1,624 | 1.454 / 1.261 |
| 31, area | Turned | 80.16 | 85 / 85 | 164 / 3,082 | 0.346 / 0.336 |
| 31, movement | Turned | 80.00 | 85 / 80 | 1,352 / 3,102 | 2.033 / 1.995 |
| 36, identical edits | Turned | 80.00 | 85 / 80 | 256 / 3,466 | 0.572 / 0.562 |

For the isolated cells, imageruler gives width / spacing of 85 / 80 nm for row 15 and 85 / 105 nm for rows 31 and 36. For the unedited templates the direct gaps are 65.00, 74.33 and 70.18 nm. On row 31 the unedited turned template already reads 85 / 80 nm under periodic imageruler, illustrating why the chosen Euclidean corner distance is a separate test. Charging all changed pixels against the supplied mask reduces the apparent difference between row 31 edits. The optical comparison uses the common turned template. Absolute power changes against the supplied template are also in the [four-color records](../runs/Optics/O12_score.json).

The two distinct pairs satisfy a symmetric trigger for further testing. This screen alone cannot establish broadband superiority, a manufacturing benefit or a general relationship between changed area and power perturbation. The [fuller protocol](../runs/Optics/O12b.md) requires both fine numerical resolutions and separates seven new colors from the four repeated ones.

## Broadband confirmation on the two distinct pairs

The [156-solve confirmation](../runs/Optics/O12b_score.json) passed the predefined numerical and response-change tests on both pairs. At each resolution the comparison covers 22 absolute +1 efficiencies, with two circular inputs at each of eleven sampled wavelengths. Four wavelengths overlap the earlier screen. The other seven give the same direction when analyzed alone. All numbers in the table are percentage points of absolute power. The difference is movement RMSE less area RMSE.

| Row | Fourier modes | Area RMSE | Movement RMSE | Difference | Difference on seven additional colors |
| --- | ---: | ---: | ---: | ---: | ---: |
| 15 | 885 | 0.540 | 1.187 | 0.647 | 0.663 |
| 15 | 1,207 | 0.530 | 1.169 | 0.639 | 0.647 |
| 31 | 885 | 0.308 | 1.757 | 1.449 | 1.362 |
| 31 | 1,207 | 0.311 | 1.746 | 1.434 | 1.334 |

At 1,207 modes the largest single-channel absolute power change on row 15 is 0.974 points with area and 2.471 with movement. The row 31 values are 0.755 and 4.103 points. Power preservation can conflict with efficiency. On row 31, the mean absolute efficiencies are 67.56% on the common turned template, 67.72% after area repair and **68.61% after movement repair**. The minimum relative efficiencies are 71.98%, 72.51% and 74.70%, respectively. A designer seeking maximum power may therefore prefer the larger edit. The smaller edit better preserves the starting response across the measured channels.

For the six candidate masks at 615 modes and the two spectral endpoints, the [precision and subdivision checks](../runs/Optics/O12b_controls.json) found a largest single-versus-double discrepancy of 0.00226 percentage points. Doubling quadrature density in each direction changed a signed repair contrast by at most 0.199 points. The largest energy imbalance was below 0.000067 in single precision and below 4 × 10⁻¹⁴ in double precision. Across all checks the stored field timings sum to 5,179.6 CPU seconds and 5,282.0 wall seconds, excluding interruptions. Peak process memory was 1,352,400,896 bytes.

These are two selected numerical cases. Neither the sampled wavelengths nor the precision checks establish continuous-band response or behavior after fabrication. Both repairs meet the assumed 80 nm direct requirement. The starting masks already satisfy their nominal 60 nm direct spacing guarantee.

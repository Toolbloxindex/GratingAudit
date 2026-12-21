# Grating Audit

Two practical checks for a periodic optical library. How far apart can the supplied shapes be placed? And can two arrangements with the same isolated-cell score steer different amounts of light once the whole grating is simulated?

## Try the offline tools

- Open [Grating.html](demo/Grating.html) in a browser to turn the eight elements of a public design, choose the wavelength and polarization, and inspect the diffracted power. This numerical example is selected from development layouts.
- Open [Clearance.html](demo/Clearance.html) for the exact spacing calculator. Try a synthetic input or choose a compatible binary library JSON file on your device. It stays in the browser. The downloadable placement report includes moves, closest corners and the applicable geometric upper bounds. An independent [standard-library verifier](notes/CLEARANCE.md#reading-and-checking-a-saved-placement) checks it against your input.

The interfaces work in English and Spanish. Each opens directly in a modern browser. They do not measure fabricated performance.

## The spacing result

**The default target is 60 nm. Every measured intercell gap meets it.** A 30 nm empty frame on either side enforces this. The files specify different local targets. Requiring those same distances between neighboring cells is a separate engineering decision.

The [pinned collection](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library/leaderboard.txt) has 42 records by Martin F. Schubert. Three were used for development. Six of the remaining 39 had fractional pixels and were excluded without rounding. Individual-cell recomputation matched the public dimensions on all 33 held binary masks. All met their own local targets.

**Thirteen held files ask for 80–120 nm locally.** In an exploratory audit of that subset, 1/13 also achieved that direct clearance between cells as supplied. A common turn or centering left the count at 1/13. Integer shifts and half-turns, allowing either common orientation, raised it to 4/13. Nine could not reach those distances with the order and pitch fixed, even with independent quarter-turns. Eight fail because each cell faces its own periodic copy. In the ninth, neighboring elements impose the limit. The reviewed check of all 128 possible initial indices confirms the same direct 1/13 and 4/13 outcomes for every optical selection. The original source axis check stopped when centered reflections differed across elements. The [follow-up](runs/Optics/O3f_review.md) uses actual reflection axes in a separate optional comparison. [Source targets and measured dimensions](runs/Optics/O3e_rows.csv).

The prespecified subgroup used a different criterion. Fourteen held masks had a measured local minimum of at least 70 nm.

| Test on those 14 | Cases at least 10 nm below their local minimum |
| --- | ---: |
| Periodic imageruler measurement of the supplied assembly | 12 |
| Better of the two common orientations by the same measurement | 11 |
| Forced by the distance to the cell's own periodic copy | 8 |
| Largest physically attainable intercell gap, even with independent quarter-turns | 9 |

The latter two rows concern direct distances between closed pixels. They are a different measurement from imageruler. The first proposed one-axis placement algorithm failed to raise the periodic imageruler minimum by at least 10 nm beyond the stronger of switching and centering in any of the 33 masks. A later exact two-axis solver answers the intercell distance question. It does not repair every design. [Proof and assumptions](notes/CLEARANCE.md) · [Measured and optimized gaps](runs/Optics/O3c_rows.csv) · [Source digests](runs/Optics/Public-artifacts.csv).

The [least-change repairs](notes/REPAIR.md) examine the three cases newly meeting the additional 80 nm clearance. With a free choice of common template at index zero, the smallest occupied area displaced is 1.29%, 0.61% and 0.94%. Horizontal shifts and half turns suffice. The minimum-cell and translation control exceeds 5% in two cases. A separate [four-color screen](runs/Optics/O12_score.json) measures the change in coupled absolute power against each chosen template. The two distinct area repairs perturb it less in that screen. The [eleven-color comparison](runs/Optics/O12b.md) requires the difference to persist at finer numerical resolutions.

At 885 and 1,207 modes, the eleven-color RMSE of the power change with minimum movement minus that with least changed area is +0.65 and +0.64 percentage points on row 15, and +1.45 and +1.43 points on row 31. Four colors overlap the initial screen. Seven were checked separately. Both cases pass the stated broadband test. Preserving a particular response is a distinct goal from increasing efficiency. [Full test and numerical controls](runs/Optics/O12b_score.json).

## What it costs to restore clearance on row 26

The only obstruction involving two neighboring shapes can be removed by swapping elements 5 and 6, numbered from zero. The direct gap grows from 70 to 95 nm, clearing the extra 80 nm requirement. The local optical cost is substantial. Worst relative steering falls from 87.24% to 73.00%. No order on this fixed library does better while meeting that direct gap.

The full local search evaluated 5,040 cyclic orders with 128 orientation choices each. The two widest elements must be separated and have the same orientation parity. This simple rule identifies 230,400 feasible choices, of which 896 match the highest-mean orientation selected for their order. A separate direct Fourier calculation reproduced all 645,120 local evaluations. Even allowing any index, the best feasible local score is the same as the best simple swap. This one selected row gives a cost estimate under the isolated approximation. Its coupled performance requires a separate check.

[Order calculation](notes/ORDER.md) · [Selected arrangements](runs/Optics/O9_score.json) · [Independent verification](runs/Optics/O9_verify.json).

## The optical result

On public row 24, the published local worst relative score is 86.8681%. An independent eleven-wavelength FMMAX calculation gave 86.8659% and 86.8668% on the two equivalent masks. The common rotation is an exact symmetry of the mathematical local model. Tiny numerical differences remain in separate solves.

The physical simulation kept the eight-cell row fixed, rotated each shape by 90°, and propagated the coupled fields. At 1,207 Fourier modes the fraction of unpolarized incoming power sent into order +1 changed as follows.

| Wavelength in nm | Supplied | Turned | Change in percentage points |
| ---: | ---: | ---: | ---: |
| 450 | 41.08% | 44.82% | +3.74 |
| 550 | 66.25% | 69.85% | +3.59 |
| 650 | 81.92% | 75.06% | -6.86 |

The three-color mean changed by +0.16 points. A larger minimum relative efficiency can coexist with a red-light loss. Treat this as a color-dependent engineering choice. It does not improve the official leaderboard score.

A separate 10 nm time-domain grid gave a red-light change of -6.64 points. The 20 nm grid gave -5.54. The initial short-pulse energy check failed. The longer, tapered follow-up met the stated numerical tests. [Time-domain record](runs/Optics/O2b_score.json).

Across the eleven sampled colors at 1,207 modes, the turn changes the worst relative efficiency by +5.50 points and the mean absolute efficiency by +0.76 points. The worst single-channel absolute change is -6.89 points. For unpolarized input the change at 630 nm is +14.43 points, against -6.86 points at 650 nm. The prespecified broadband gain criterion failed. [All eleven colors](runs/Optics/O5_score.json).

[Intermediate wavelengths](notes/SAMPLING.md) reveal a missed feature on the turned mask. At 600 nm the finest-grid unpolarized power is 62.19%, 8.30 points below the straight-line estimate from 590 and 610 nm. A simple midpoint catches it. The threshold-centered strategy fails to improve on that control.

The process-stress test failed. A one-pixel erosion reverses the relative advantage at both checked resolutions. Dilation reduces each guard to 25 nm and takes the nominal 60 nm spacing guarantee out of scope. [Stress results](runs/Optics/O5b_score.json) · [Changed masks and distances](runs/Optics/O5b_geometry.json).

[Physical derivation](notes/PHYSICS.md) · [Convergence results](runs/Optics/O1_score.json) · [Reproduction steps](notes/OPTICS-REPRODUCTION.md) · [Source acknowledgments](notes/SOURCES.md).

## Separate spectral sampling control

A [finite-grid test on D-Flat](notes/DFLAT.md) checks two different repeated-cell libraries. Of 159 ellipse size pairs passing an illustrative eleven-color cutoff, 13 fell below the safety margin at intervening wavelengths. The learned extra probes tied simple bisection. The result concerns an isolated periodic cell and cannot predict coupled behavior here.

## Reproducibility

Run python -m optics.validate from this directory for local receipt checks without fetching data. Node can test the interactive readouts with node exhibit/check.cjs and the synthetic geometry with node exhibit/check_clearance.cjs --synthetic. Use a fresh working folder for expensive reruns.

The public data can be obtained from the linked sources. The independent physical checks, controls and documented failures are included. No raw designs, credentials, downloaded libraries, trained models or external accounts are required to inspect the results. The contours shown for the selected public design are simplified for display. See [the MIT notice](exhibit/INVRS-LICENSE.txt).

The [optional calibration notebook](demo/Calibration.ipynb) and [matching CLI](demo/calibrate.py) open in inspection mode. The CPU implementation was used for this study. GPU availability, cost and speed were not measured.

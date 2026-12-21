# Which repair keeps the light?

**Stop the general repair rule.** A larger gap can be recovered geometrically. In one of the two deliberately contrasting cases the added space cost too much useful light. The design review should retain the layout-specific optical comparison.

The source is the [invrs-io grating library](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library/leaderboard.txt). I selected the two layouts with the smallest and largest required transverse changes in the [geometric experiment](../pitch/README.md) before calculating their coupled fields. Both used the best 11-wavelength *mean absolute* result on each side, so a method could not win by switching orientations at every wavelength.

| Simulated quantity | Row 11 | Row 32 | Limit |
|---|---:|---:|---:|
| Applied transverse pitch | 440 nm | 410 nm | 400–445 nm |
| New intercell gap | 120 nm | 100 nm | Local target applied between cells |
| Mean incoming power sent to +1, before | 68.00% | 65.88% | — |
| Mean incoming power sent to +1, after | 63.34% | 65.30% | — |
| Mean change | −4.66 pp | −0.58 pp | ≥ −2 pp |
| Change in minimum absolute power | −4.03 pp | −0.98 pp | ≥ −5 pp |
| Change in worst relative efficiency | −2.07 pp | −0.88 pp | ≥ −5 pp |
| Worst single-wavelength change | −8.62 pp at 610 nm | −2.94 pp at 590 nm | ≥ −8 pp |
| Decision at both full-grid resolutions | **Stop** | **Pass** | Both had to pass |

A percentage point is a difference of one in the percentage scale. Absolute efficiency uses incoming power and averages the two circular input polarizations. Relative efficiency measures the share of all transmitted power reaching the useful order, separately by polarization. Differences between minima and the worst same-wavelength change can differ.

## What moved

The [frozen study](PLAN.md) used the same eight shapes in the same order. Their 3.2 μm period in the steering direction was unchanged. Each row has 128 independent orientation classes at the original 400 nm pitch. All 128 were feasible at 410 nm on row 32. Only 64 were feasible at 440 nm on row 11. The highest local mean score retained class zero on both. Both original orientations were tested. Row 11 permitted only one repaired common orientation. For its winning repair, the seventh cell rotated 180° and moved −5 nm along the row. The eighth moved +10 nm. Row 32 met its larger gap without shifting or turning any of its cells. In both cases the winning 400 nm reference is the supplied layout. The [interactive audit](../GratingAudit.html) links each spectrum to these exact placements.

## Why the conclusion survived the numerical checks

FMMAX reproduced all three reported isolated metrics per row within 0.1 percentage point. Changes in complex precision shifted the endpoint metrics by less than 0.00026 points. Doubling quadrature moved them by at most 0.399 points. The largest energy defect was 0.000159 of incident power. A stored 400 nm case and analytic flat-film tests passed. See the [pre-solve amendments](AMENDMENTS.md) and [full score record](score.json).

On all eleven wavelengths from 450 through 650 nm, 615 and 885 modes gave the same decisions and the same winners. Rechecking the winning comparisons at 450, 550, 610 and 650 nm with 1,207 modes shifted the effects by at most 0.266 points. The row 11 loss at 610 nm was still 8.80 points. A larger transverse cutoff on that widened geometry moved the useful power by at most 0.088 points. The passing row's worst single-color loss at 590 nm was **not** among the four prespecified high-resolution checks. This is a finite-grid result. Neither off-grid performance nor manufacturing yield is guaranteed.

The recorded 184 field and control solves used 4,054.31 CPU seconds. Isolated selection used 499.31, giving 4,553.63 total. Elapsed segments totaled 4,759.31 seconds and maximum working set was 1,575,157,760 bytes. Setup, pauses and the aborted selection overhead described in the amendments are excluded. No Colab compute units, purchase or external submission.

## Reproduce

From the repository root, `python -B -S power/score.py --check` validates the archived selection, field receipts, controls and comparisons offline with Python 3.12. To check the layouts against source or repeat the field simulations, follow [the reproduction notes](../REPRODUCE.md).

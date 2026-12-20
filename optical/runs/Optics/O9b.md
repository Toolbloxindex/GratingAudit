# O9b. Does the optical cost of one spacing repair survive a coupled calculation?

20 December 2026, 23:29 UTC. Follow-up on the sole geometry-selected example in O9. Its original local worst relative score is 0.87245. The best feasible design under every O9 comparison is one simple swap, of zero-based cells 5 and 6. The recomputed local minimum is 0.72997. The initial local utility gate therefore failed. This study does not reopen that decision. No coupled row 26 field has been computed in this project. A willingness to turn a phase pattern into a legal spacing solution has no value if steering fails.

## Fixed physical comparisons

Keep the original mask source and thickness, 5 nm raster, 400 nm pitch, 30 nm guards, normal incidence through fused silica, lossless surroundings and the two circular inputs. Fix all elements in the positions and orientations supplied. Besides the original arrangement, test the one unshifted swap. These are the two O9 local choices at index zero. Their direct clearances are 70 and 95 nm. The first is unsuitable under the extra 80 nm spacing requirement, but both satisfy the 60 nm default. Record each exact mask digest and the O9 selection file digest before any field calculation.

Use both common quarter-turn variants as matched orientation controls at the first two resolutions. Their direct gap is below the requested 80 nm because a wide shape faces its own periodic copy. They are ineligible controls. Do not select among those orientations after seeing the results. The primary pair is the unturned original and the unturned swap. Compute both at 11 wavelengths from 450 through 650 nm, separated by 20 nm, at every resolution.

## Resolution and control plan

1. SPECTRA-RCWA normal-vector formulation. Run the four cases at 385 modes and 615 modes in complex single precision. Verify total power balance for both inputs within 0.001. At 615 modes compare all absolute and relative channels for each primary design at 450, 630 and 650 nm to double precision. Require absolute deviations at most 0.001. In double precision require energy errors at most 0.000001. At 450 and 650 nm also recompute 615-mode single precision on the same physical raster with every 5 nm pixel subdivided into four squares. Compare primary contrasts within 0.010. Any failed numerical control stops escalation and retains completed data.
2. Run the fixed primary pair at 885 and 1,207 modes in complex single precision with the same flux tests, regardless of the initial sign. Report convergence, output power at every wavelength and dependence on orientation. Never substitute a better-looking wavelength subset.

## Decision

Report the worst relative efficiency over all 22 circular inputs per mask, with the signed change defined as swap minus original. A substantial predicted cost survives only if that change is at most −0.05 at 615, 885 and 1,207 modes and changes by at most 0.015 between the top two levels. If that fails, retain the exact values, sign and discrepancy. A large reversal is grounds for a separate check, not an invitation to select a different swap. Secondary metrics are the minimum unpolarized +1 fraction of incident power across 11 wavelengths, the mean absolute power, mean relative power and wavelength-by-wavelength absolute contrasts. Compare the unknown physical gap between the chosen pair only. A complete isolated search never certifies the global coupled optimum.

One CPU worker, 1.9 GB working-set guard, 3,500 CPU seconds including precision and quadrature checks. No change to external systems or pending O8 cases. No fabricated-device, source-defect or broad performance claim.

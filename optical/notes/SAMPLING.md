# A missed feature between sampled colors

The coupled row 24 audit asks whether eleven colors are sufficient for a downstream engineering question. It does not change the sampled challenge score. At 385 modes the largest interpolation deficit among 22 probes centered on channel openings was at 522.25522409 nm on the turned mask. The matched 22 uniform probes and the ten midpoints both identified 600 nm on that same mask. That shared point gives one observation, not two independent replications.

| Coupled Fourier modes | Centered probes, 522.255 nm | Uniform and midpoint probe, 600 nm |
| ---: | ---: | ---: |
| 615 | 1.56 points | 8.56 points |
| 885 | 1.40 points | 8.44 points |
| 1,207 | 1.46 points | 8.30 points |

At 600 nm the finest-grid linear interpolation of 590 and 610 nm predicted 70.49% of unpolarized incident light in order +1. The calculated power was 62.19%. Both circular inputs were included. This is a local interpolation miss. It does not set a new minimum for the entire band. The additional samples around the channel openings failed to beat the simpler controls.

The air-side fifth-order cutoff is 640 nm on this geometry. On the supplied mask, the calculated 639.5 nm power exceeded the interpolated prediction by 11.78 points at 1,207 modes. The two fifth orders carried about 0.28% of the incident light at that point. A large deviation near the cutoff and a change of open-order count are observable. The test does not identify a sole physical cause. The finite sweep does not certify performance on a continuous wavelength interval.

The thresholds use the 3.2 µm by 0.4 µm row and the original substrate dispersion. There are eleven distinct cutoffs between 450 and 650 nm. None is sampled at exact grazing. The assignment, fine-grid checks and comparison criteria are documented in [O10](../runs/Optics/O10.md). See the [coarse search](../runs/Optics/O10_low.json), [fine-grid validation](../runs/Optics/O10_high.json) and [sampling code](../optics/o10.py).

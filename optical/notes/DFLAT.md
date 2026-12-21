# A separate finite-frequency check on D-Flat

The [D-Flat paper](https://deanhazineh.github.io/publications/DFlat/DFlat_paper.pdf) describes broadband FDTD libraries for repeated scatterers. The [pinned public loader](https://github.com/DeanHazineh/DFlat/blob/ea91d4fb45684cd4ea3e5b7652ebe25d39c1e637/dflat/metasurface/datasets.py) provides two 350 nm periodic cells containing a 600 nm tall TiO₂ nanofin or nanoellipse. Each stored table has two polarization responses on a 49 by 49 size grid at wavelengths 310 to 750 nm in 1 nm steps. Size coordinates span 60 to 300 nm. The design grid is densely correlated. We use 1,225 unique size pairs from one triangle and both polarizations. The other triangle checks a change of orientation. These repeated cells are separate from the coupled grating and have no comparable 60 nm guard guarantee.

The finite target uses all 201 published frequencies represented by wavelengths from 450 through 650 nm. Eleven coarse samples start at 450 nm and advance by 20 nm. A provisional pass requires the lowest sampled transmission across both polarizations to reach 0.80. A severe miss occurs when the full finite-grid minimum falls below 0.75. These thresholds were chosen for the test. They are neither design requirements from D-Flat nor measurements of hardware.

| Shape | Provisional passes | Severe misses | Lowest hidden value | Hidden after four probes learned on rectangles | Hidden after four low-first midpoint probes | Hidden after four substrate-cutoff probes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rectangles, schedule fitting | 99 | 11 | 0.540 | 0 | 0 | 11 |
| Ellipses, transfer | 159 | 13 | 0.487 | 0 | 0 | 13 |

**The transfer test failed.** There were fewer than the required 20 baseline misses on ellipses, and the fitted schedule had no advantage over the best simple alternative. Two extra probes already flag all 13 misses by either low-first midpoint selection or bisection beginning at the blue end. Even 20 probes centered on the silica threshold miss all 13. A conservative policy resolving each remaining provisional pass at every frequency saves 2,457 of 30,210 extra ellipse samples, 8.13%, against full rescoring of the coarse passers. This accounting favors frequency-domain engines with one solve per wavelength. Broadband time-domain engines can provide many samples together.

No small probe set certifies a pass. At a 0.60 target, 97 of 384 coarse-passing ellipses fall below 0.55 and 18 of them remain hidden after 20 low-first probes. Across all 1,225 ellipses, 383 eleven-sample minima exceed the corresponding finite-grid minima by 0.05 or more. At a 0.90 target there are no severe misses. The result depends on the specified decision.

## Interpretation and limitations

The dataset loader takes the square root of the raw transmission to obtain its modeled amplitude. This audit uses the unmodified stored transmission. Within this band, 202,062 of 965,202 nanofin entries and 290,823 of 965,202 nanoellipse entries exceed one, with maxima 1.02031 and 1.02100. The exact normalization was not established. Treat the results as comparisons in stored units. They cannot establish an energy balance. Transposing the dimensions and exchanging polarizations gives maximum absolute differences over all 441 wavelengths of 1.16 × 10⁻⁷ or less for rectangles and 0.0291 or less for ellipses. Lower-triangle sensitivity excluding the diagonal preserves the 11 and 13 severe misses at 0.80.

D-Flat also publishes separate [material index tables and interpolation code](https://github.com/DeanHazineh/DFlat/blob/ea91d4fb45684cd4ea3e5b7652ebe25d39c1e637/dflat/rcwa/material_utils.py). Both refractive indices have zero imaginary part at the sampled band points. The silica first-order propagation threshold at this pitch is 511.600696 nm under linear interpolation of that table. Using the table to choose probes does not establish that the separate FDTD libraries used the same material parameters. The sampling result does not transfer automatically to a coupled device.

## Reproduction

The [D0 protocol](../runs/Optics/D0.md) and [D1 protocol](../runs/Optics/D1.md) precede full-body downloads. The [D1 freeze](../runs/Optics/D1_lock.json) predates the held ellipse download. Inspect the aggregate [rectangle](../runs/Optics/D1_fin.json) and [ellipse](../runs/Optics/D1_ellipse.json) records offline. The original arrays and URLs containing query keys are excluded. The [rectangle audit](../runs/Optics/D0_fin.json) and [ellipse audit](../runs/Optics/D0_ellipse.json) record source hashes, dimensions and ranges.

A full replay requires Python, NumPy, SciPy, requests and h5py. The recorded h5py version was 3.16.0. With public internet access, run `python -m optics.dflat_replay --public` from the study root. This requests the pinned Python loader as plain text, two MAT data tables from its upstream public links and two package dispersion tables, totaling about 63.1 MB. It never imports downloaded source code. Subsequent local checks use `python -m optics.dflat_replay`. Raw arrays stay in `cache/dflat` and source terms apply separately.

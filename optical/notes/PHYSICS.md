# Why a common turn can change a coupled grating

The [public meta-atom library problem](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py) selects eight elements of a chromatic grating. It simulates each element in a periodically repeated 400 nm square unit cell. It then uses a discrete Fourier transform of the complex transmitted zeroth-order amplitudes to predict the steered order of the library.

## Exact isolated-cell degeneracies

Let \(J_i\) be the Jones matrix of cell \(i\) at normal incidence. The in-plane rotation of that cell through angle \(\theta\) acts by conjugation. In a circular basis the two diagonal elements are unchanged and the two off-diagonal elements acquire phases \(e^{\pm 2i\theta}\). At a quarter turn both phases equal −1. Turning every cell by 90° multiplies the same converted polarization component in every summand by −1. The squared Fourier amplitudes for either circular input are therefore unchanged in all output orders. Turning any individual cell by 180° leaves its matrix unchanged. A pure in-cell translation is also invisible in the isolated zeroth order, since both incoming and outgoing transverse wave vectors vanish.

The source deliberately uses \(2^7\) orientation representatives for eight cells. This removes a known exact degeneracy in the isolated model. It is not a scoring error.

## The physical calculation

The assembled grating has a 3.2 µm by 0.4 µm period. Its deflection direction remains fixed when the eight shapes turn independently in place. Adjacent cells no longer repeat the same dielectric contour. The coupled grating need not share the isolated invariance. [Chen et al.](https://www.nature.com/articles/s41467-023-38185-2) and prior work already discuss the importance of coupling. This study tests a specific set of public design choices. No fabricated-device claim follows.

Normal illumination comes through fused silica and exits into air. The mask is binary TiO₂ with the public dispersion table and the stored thickness. The independent physical comparison assumes lossless materials. The challenge reproduction includes its small numerical extinction convention. Report incident power sent to order \(+1\) as the absolute efficiency. Divide it by total transmitted power for relative efficiency. For unpolarized incidence average the two orthogonal input powers before taking a ratio. The worst relative score in the study takes the lower value across all wavelengths and both circular inputs. This differs from the minimum unpolarized absolute power used for the motion experiment.

An actual mirror symmetry remains. Reflecting the full grating across \(y\to-y\) preserves the target order \((+1,0)\), exchanges circular input handedness and preserves unpolarized and worst-handed powers. Where each cell has a suitable mirror plane, a subset of half-turns realizes this reflection exactly. O6 tests the identity numerically before reducing the number of cases.

## Reference and validation hierarchy

1. The independent vector Fourier solver checks flat films, isolated symmetries, energy, translation phases and agreement with a different propagator. It is an exploratory screen and does not determine the true benchmark choice.
2. The independent FMMAX reproduction uses the [leaderboard settings](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/src/invrs_leaderboard/utils.py) of approximately 300 modes, eleven wavelengths from 450 through 650 nm and CPU double precision. The initial default-gym attempt used only three wavelengths and failed to reproduce the leaderboard. Its report is retained.
3. [SPECTRA-RCWA](https://github.com/hyoseokp/spectra-rcwa) propagates the full coupled grating at 615, 885 and 1,207 Fourier modes. All reported target powers include the appropriate outgoing propagation factor. Separate tests check numerical precision, energy and repeated subpixel quadrature.
4. A separate three-dimensional time-domain Yee solver tests the 650 nm result with a different field discretization and boundary model. Only zero transverse \(y\) order propagates at this wavelength in either medium. The fields at two planes in each homogeneous region separate forward and backward power with discrete dispersion accounted for. The initial short pulse failed the energy check. With a longer tapered measurement the incident power sent into order +1 fell by 5.54 points on a 20 nm grid and by 6.64 points on a 10 nm grid, against 6.86 points from the Fourier simulation. The finer time-domain result had at most 1.23% energy imbalance. The independent check concerns only the red-light contrast in this one selected case.
5. The selected case is a demonstration. Transfer to further layouts, response to realistic process errors and a gain over direct orientation switching are distinct questions. They require separate evidence.

Neither energy conservation alone nor agreement between two discretizations establishes fabrication performance. Convergence, numerical controls, geometry constraints and the intended optical objective must all be inspected.
## O5b process stress

Four deterministic perturbations of the row 24 contrast were assessed at 450, 550 and 650 nm, with two circular inputs at both 615 and 885 modes. Positive changes favor the quarter-turned layout. Values below are percentage points at 885 modes. The red column uses unpolarized power sent into order +1 divided by incident power. The relative column is the difference of the two minima over six input channels, each normalized to all transmitted power.

| Change from nominal | Red change | Worst relative change | Direct gap in nm, supplied / turned |
| --- | ---: | ---: | ---: |
| Height −10 nm | −9.92 | +3.41 | 65 / 60 |
| Height +10 nm | −3.70 | +5.98 | 65 / 60 |
| One-pixel erosion | −1.41 | −2.11 | 75 / 70 |
| One-pixel dilation | −1.04 | +5.19 | 55 / 50 |

The registered stress rule failed. In particular, a one-pixel erosion reverses the relative advantage at both Fourier resolutions. These are digital cross-shaped one-pixel morphology tests at 5 nm per pixel. They do not measure fabrication yield or a calibrated isotropic etch. The nominal 60 nm guarantee relies on two 30 nm guards. Dilation reduces each to 25 nm and falls outside that nominal rule. See the [power responses](../runs/Optics/O5b_score.json) and [geometric checks](../runs/Optics/O5b_geometry.json).

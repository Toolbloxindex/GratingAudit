# GratingAudit

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Live Interactive Review](https://img.shields.io/badge/Viewer-Live%20GitHub%20Pages-0b6623.svg)](https://toolbloxindex.github.io/GratingAudit/)

GratingAudit verifies exact intercell clearance bounds on eight-cell optical metasurface gratings from the `invrs-io` meta-atom library and evaluates the full-wave RCWA efficiency cost of spacing repairs. Increasing transverse pitch restores stricter 80–120 nm intercell gaps in eight of nine fixed-pitch-impossible layouts, while full-wave simulations of two preselected repairs reveal a decisive optical tradeoff (Row 11 stops at **−4.66** percentage points mean first-order power loss; Row 32 passes at **−0.58** percentage points).

[**Open live interactive review**](https://toolbloxindex.github.io/GratingAudit/) · [Offline HTML](GratingAudit.html) · [Clearance calculator](https://toolbloxindex.github.io/GratingAudit/optical/demo/Clearance.html) · [Orientation viewer](https://toolbloxindex.github.io/GratingAudit/optical/demo/Grating.html) · [Reproduction guide](REPRODUCE.md)

![The loss in first-order power varies with wavelength. Row 11 lost 4.66 percentage points on average and row 32 lost 0.58.](viewer/response.svg)

## Pitch expansion vs. first-order optical power

Increasing transverse pitch restores spacing on layouts where fixed 400 nm placement is geometrically impossible, but full-wave simulations across eleven wavelengths (450–650 nm) show that optical cost depends strongly on the design:

| Selected layout | Additional intercell requirement | Smallest transverse pitch with simple moves | Change in mean useful light | Optical screen |
| --- | ---: | ---: | ---: | --- |
| Row 11 | 120 nm | 440 nm | −4.66 percentage points | Stop |
| Row 32 | 100 nm | 410 nm | −0.58 percentage points | Pass on the grid |

Row 11 lost **8.62** percentage points at 610 nm (**8.80** points in a higher-resolution check). Row 32 met all four preregistered thresholds at both resolutions across all eleven wavelengths. These paired outcomes stop any blanket recommendation to add pitch without checking the coupled optical response ([full comparison, selection, and CPU costs](power/README.md)).

## Fixed-pitch (400 nm) repair tradeoff

For layouts able to meet an **additional 80 nm** intercell gap without increasing the 400 nm pitch, two deterministic repair rules were compared: displacing the least occupied area from a shared starting template versus modifying the fewest cells and then minimizing motion. On Row 36 both rules select identical geometry; on Rows 15 and 31 they separate cleanly:

| Design | Area displaced (least-area vs. fewest-cell) | RMS change (least-area) | RMS change (fewest-cell) |
| --- | ---: | ---: | ---: |
| Row 15 | 1.29% vs. 5.63% | 0.530 points | 1.169 points |
| Row 31 | 0.61% vs. 5.06% | 0.311 points | 1.746 points |

Values report absolute first-order efficiency changes over both circular input polarizations across eleven wavelengths at **1,207** Fourier modes. The least-area rule preserved the initial spectrum better at **885** modes and on seven additional wavelengths as well. On **Row 31**, however, the fewest-cell repair sent more light into the desired order, averaging **68.61%** against **67.72%** for least-area and **67.56%** initially ([spectra and all 156 simulation checks](optical/notes/REPAIR.md)).

## Geometric clearance proofs

- **Baseline compliance:** All **36** binary designs in the pinned [`invrs-io` meta-atom library](https://github.com/invrs-io/leaderboard/tree/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library) already satisfy the default **60 nm** intercell gap. Enforcing a larger local target across cell boundaries is an additional engineering screen, not a defect in the public score.
- **Fixed-pitch impossibility:** Of **33** layouts held back from development, **13** had a local target gap of 80–120 nm. One already satisfied that gap between cells as supplied, four achieved it at the fixed 400 nm pitch by moving existing shapes, and **nine** are proved impossible under the supplied element order, 30 nm margins, quarter turns, and continuous translations ([independent certificates](continuous/README.md)).
- **Transverse pitch sweep:** Increasing transverse pitch from 400 nm to 445 nm in 5 nm steps restored clearance in **eight of nine** hard cases. Small shifts and half turns matched the more complex search (8/9), while padding with a common turn recovered 4/9 ([minimum pitch by row](pitch/README.md), [independent pitch proof](continuous/PITCH_CHECK.md)).

## Quickstart and offline verification

Open the [**live interactive review**](https://toolbloxindex.github.io/GratingAudit/) in a browser, or save [GratingAudit.html](GratingAudit.html) and open it locally with zero installation or network calls. Under **Spacing**, vary pitch and export placements; under **Power**, compare Rows 11 and 32; under **Repairs**, compare spectral fidelity against mean efficiency.

To audit all archived receipts, locked plans, and interactive builds offline from the repository root (Python 3.12 standard library, plus optional Node.js):

```sh
python -B -S verify.py
python -B -S verify.py --node
```

`verify.py` validates all **967** hashed optical files, both locked pitch and power studies, and the exact HTML build; adding `--node` exercises all **1,800** placements, spectral comparisons, and altered-export checks. For raw-mask geometry verification (`--raw`) and full CPU RCWA replay with `fmmax` and `spectra-rcwa`, see [REPRODUCE.md](REPRODUCE.md).

### Companion viewers

- [**Clearance calculator**](https://toolbloxindex.github.io/GratingAudit/optical/demo/Clearance.html) ([offline HTML](optical/demo/Clearance.html)): inspect compatible layout files locally and export placements verified against original masks.
- [**Orientation viewer**](https://toolbloxindex.github.io/GratingAudit/optical/demo/Grating.html) ([offline HTML](optical/demo/Grating.html)): compare the isolated-cell approximation (which scores a tie under a common quarter turn) against coupled field simulations (+14.43 percentage points at 630 nm, −6.86 at 650 nm, with 7 of 11 sampled wavelengths worse). See [optical/README.md](optical/README.md) for numerical controls, time-domain cross-checks, and failed generalizations.

## Scope, upstream citations, and disclosure

- **Upstream sources:** Source layouts come from one contributor, Martin F. Schubert, within the [`invrs-io/gym`](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py) challenge and [`invrs-io/leaderboard`](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/src/invrs_leaderboard/utils.py#L244-L259), evaluated with [`fmmax`](https://github.com/invrs-io/fmmax) (v1.7.1) and [`spectra-rcwa`](https://github.com/hyoseokp/spectra-rcwa) (v1.7.4). Prior work on neighboring-element coupling and intercell gap screening includes [Chen et al. (Nature Communications, 2023)](https://www.nature.com/articles/s41467-023-38185-2) and [Ueno et al. (Nanophotonics, 2023)](https://www.degruyterbrill.com/document/doi/10.1515/nanoph-2023-0329/html); see [optical/notes/SOURCES.md](optical/notes/SOURCES.md) for complete citations and licenses.
- **Limits:** No upstream raster masks are bundled, display contours are approximations, and optical examples are simulations of ideal periodic structures without experimental or foundry validation. No endorsement by upstream dataset or solver authors is implied.
- **Research disclosure:** Prepared by Tomás Correia (Delft University of Technology, [ORCID 0009-0002-4052-0142](https://orcid.org/0009-0002-4052-0142)). AI tools assisted with code review, verification scripting, and exposition; archived results and placement proofs are checked offline via `verify.py`, and independent specialist peer review remains pending.

## License and attribution

Original code and documentation in this repository are licensed under the [MIT License](LICENSE). Simplified contours in [`viewer/records.json`](viewer/records.json) and the HTML viewers derive from the `invrs-io` dataset linked above and remain subject to the upstream [MIT license notice](optical/exhibit/INVRS-LICENSE.txt).

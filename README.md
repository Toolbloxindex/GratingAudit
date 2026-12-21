# GratingAudit

**What happens to the light when you move a grating’s individual shapes farther apart?** Explore complete eight-cell layouts, verify the gap between neighboring shapes and see how a repair changes the spectrum. All examples use measured distances on published designs and simulated optical responses.

[**Download the interactive review**](https://github.com/Toolbloxindex/GratingAudit/raw/refs/heads/main/GratingAudit.html) · [Check the results](REPRODUCE.md) · [Inspect a different layout](https://github.com/Toolbloxindex/GratingAudit/raw/refs/heads/main/optical/demo/Clearance.html)

Save the HTML file and open it locally. No installation or network connection is needed. Under **Spacing**, choose a row, adjust its pitch, inspect the closest contact and export a placement. In **Power**, compare the two preselected repairs. In **Repairs**, decide whether you want the closest match to the original spectrum or more light on average.

![The loss in first-order power varies with wavelength. Row 11 lost 4.66 percentage points on average and row 32 lost 0.58.](viewer/response.svg)

## A larger pitch can restore spacing and lose useful light

| Selected layout | Additional intercell requirement | Smallest transverse pitch with simple moves | Change in mean useful light | Optical screen |
|---|---:|---:|---:|---|
| 11 | 120 nm | 440 nm | −4.66 percentage points | Stop |
| 32 | 100 nm | 410 nm | −0.58 percentage points | Pass on the grid |

The larger repair lost 8.62 points at 610 nm. A higher-resolution simulation gave a loss of 8.80 points at that wavelength. The smaller repair met all four thresholds at the two resolutions tested across all eleven wavelengths. This stops a general recommendation to add pitch without checking the optics. [Full comparison, selection and costs](power/README.md) · [Verification and fresh replay](REPRODUCE.md)

## At the same pitch, what counts as a good repair?

For two other layouts, the goal was to meet an **additional 80 nm** gap without changing the 400 nm pitch. One rule displaced the least occupied area from a common starting template. The other altered the fewest cells and then minimized movement. In a third case, row 36, the two rules chose identical geometry.

| Design | Area displaced by the two rules | RMS change with least area | RMS change with fewest cells |
|---|---:|---:|---:|
| 15 | 1.29% vs 5.63% | 0.530 points | 1.169 points |
| 31 | 0.61% vs 5.06% | 0.311 points | 1.746 points |

The table shows absolute first-order efficiency changes over two circular inputs at eleven wavelengths, with 1,207 Fourier modes. The smaller-area repair also preserved the starting response better at 885 modes and on seven additional colors alone. **On row 31 the fewest-cell repair sent more light into the desired order**, averaging 68.61% against 67.72% for the least-area repair and 67.56% initially. This is a tradeoff on two selected layouts. [Spectra and all 156 simulation checks](optical/notes/REPAIR.md)

## Offline replay

```sh
python -B -S verify.py --node
```

With Python 3.12 and Node installed this verifies the downloaded files and exercises the three interactive tools. Omit `--node` for standard-library replay. The [full procedure](REPRODUCE.md) distinguishes checks on saved results, independent verification from raw masks and rerunning the electromagnetic solver.

## What is proved

All 36 binary designs from the [public collection](https://github.com/invrs-io/leaderboard/tree/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library) meet the default 60 nm between-cell gap. Requiring a larger local target to hold across cell boundaries is a separate engineering choice. It is not a requirement of the public score.

Of 33 layouts held back from initial development, 13 requested a local gap of 80–120 nm. One already met a matching distance between cells as supplied. Four can do so by moving the existing shapes at the same pitch. For the other nine, the fixed-pitch gap is impossible with the supplied order, 30 nm margins, quarter turns and even continuous translations. [Independent certificates](continuous/README.md) check the upper bounds.

Increasing only the transverse pitch from 400 nm up to 445 nm in steps of 5 nm restored clearance in eight of the nine hard cases. Padding and a common turn recovered four. Small shifts and half turns recovered eight, as many as the more complex search. [Minimum pitch by row](pitch/README.md) · [Independent pitch proof](continuous/PITCH_CHECK.md)

## Try a different question

- [Download the clearance calculator](https://github.com/Toolbloxindex/GratingAudit/raw/refs/heads/main/optical/demo/Clearance.html) and check another compatible file locally. Export a placement and verify it on the original input.
- [Explore a common quarter turn](https://github.com/Toolbloxindex/GratingAudit/raw/refs/heads/main/optical/demo/Grating.html). The isolated-cell approximation assigns a tie on a development layout. Coupled field simulations change steering by +14.43 points at 630 nm and −6.86 at 650 nm. Seven of the eleven sampled colors get worse.
- [Read the evidence](optical/README.md) for the numerical controls, independent time-domain cross-check and failed generalizations.

The source designs come from one contributor, Martin F. Schubert. The [challenge implementation](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py) and [leaderboard settings](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/src/invrs_leaderboard/utils.py#L244-L259) define the local comparison. [Chen and colleagues](https://www.nature.com/articles/s41467-023-38185-2) discuss neighboring-element interactions and relative versus absolute efficiency. [Ueno and colleagues](https://www.degruyterbrill.com/document/doi/10.1515/nanoph-2023-0329/html) already check between-cell gaps. Independent verification here concerns which physical distances are attainable with the original shapes and order. The [source notes](optical/notes/SOURCES.md) cover prior art and licenses.

No upstream masks are bundled. Display contours are approximations. The optical examples are simulations of ideal periodic structures, without experimental or foundry validation.

## Attribution

The simplified contours in [viewer/records.json](viewer/records.json) and the two viewers that include the contours derive from the invrs.io data linked above. The [upstream MIT notice](optical/exhibit/INVRS-LICENSE.txt) applies to that material. The original software and reports in this repository have no separate license grant. No endorsement by the dataset authors is implied.

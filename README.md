# GratingAudit

**A gap that fits can still cost useful light.** [Open the offline design review](GratingAudit.html) to move the eight shapes, see what limits their spacing, and check two simulated repairs against the same optical limits.

| Selected layout | Additional intercell requirement | Smallest transverse pitch with simple moves | Change in mean useful light | Optical screen |
|---|---:|---:|---:|---|
| 11 | 120 nm | 440 nm | −4.66 percentage points | Stop |
| 32 | 100 nm | 410 nm | −0.58 percentage points | Pass on the grid |

The larger repair lost 8.62 points at 610 nm. A higher-resolution simulation gave a loss of 8.80 points at that wavelength. The smaller repair met all four thresholds at the two resolutions tested across all eleven wavelengths. This stops a general recommendation to add pitch without checking the optics. [Full comparison, selection and costs](power/README.md) · [Verification and fresh replay](REPRODUCE.md)

## What is proved

All 36 binary designs from the [public collection](https://github.com/invrs-io/leaderboard/tree/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library) meet the default 60 nm between-cell gap. Requiring a larger local target to hold across cell boundaries is a separate engineering choice. It is not a requirement of the public score.

Of 33 layouts held back from initial development, 13 requested a local gap of 80–120 nm. One already met a matching distance between cells as supplied. Four can do so by moving the existing shapes at the same pitch. For the other nine, the fixed-pitch gap is impossible with the supplied order, 30 nm margins, quarter turns and even continuous translations. [Independent certificates](continuous/README.md) check the upper bounds.

Increasing only the transverse pitch from 400 nm up to 445 nm in steps of 5 nm restored clearance in eight of the nine hard cases. Padding and a common turn recovered four. Small shifts and half turns recovered eight, as many as the more complex search. [Minimum pitch by row](pitch/README.md) · [Independent pitch proof](continuous/PITCH_CHECK.md)

## Try a different question

- [Check another compatible file](optical/demo/Clearance.html) with the local fixed-pitch calculator. Export a placement and verify it on the original input.
- [Explore a common quarter turn](optical/demo/Grating.html). The isolated-cell approximation assigns a tie on a development layout. Coupled field simulations change steering by +14.43 points at 630 nm and −6.86 at 650 nm. Seven of the eleven sampled colors get worse.
- [Read the evidence](optical/README.md) for the numerical controls, independent time-domain cross-check and failed generalizations.

The source designs come from one contributor, Martin F. Schubert. The [challenge implementation](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py) and [leaderboard settings](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/src/invrs_leaderboard/utils.py#L244-L259) define the local comparison. [Chen and colleagues](https://www.nature.com/articles/s41467-023-38185-2) discuss neighboring-element interactions and relative versus absolute efficiency. [Ueno and colleagues](https://www.degruyterbrill.com/document/doi/10.1515/nanoph-2023-0329/html) already check between-cell gaps. Independent verification here concerns which physical distances are attainable with the original shapes and order. The [source notes](optical/notes/SOURCES.md) cover prior art and licenses.

No upstream masks are bundled. Display contours are approximations. The optical examples are simulations of ideal periodic structures, without experimental or foundry validation.

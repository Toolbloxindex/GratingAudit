# GratingAudit

A design review for periodic optical gratings. It asks which gaps can actually be built from a fixed sequence of eight shapes, and which arrangements would send more light into the desired direction. It treats the geometry and the optical calculation as separate tests.

## Why this matters

A local library can meet its width and spacing rules while two neighboring elements are too close once the row is tiled. For example, public design 24 asks for 120 nm on the individual elements. With a 400 nm pitch, identical copies along the transverse axis limit the spacing to 65 nm, even after shifting or turning individual elements. This matters for processes that would require 120 nm across the boundaries too.

In an exploratory audit of 33 binary layouts held back from initial development, 13 requested 80–120 nm of local spacing. One of those 13 already met a matching gap between cells. Four can meet it by moving the existing shapes. Nine cannot meet that gap under the fixed-pitch model, even if each shape turns independently by quarter turns. A second implementation checked the optimal squared distances for all 36 binary layouts, including three development examples. We are testing simpler placement rules and the continuous limit.

**The default 60 nm gap is already protected by the 30 nm margin on either side.** These results concern a downstream spacing requirement that is stricter than that default. The public benchmark evaluates its stated local objective. The collection comes from one contributor and is too small to estimate failure rates for the industry.

## Current studies

- The fixed-pitch study separates the distances between cells from widths and gaps inside each cell. It treats pixels as closed 5 nm squares.
- The [pitch experiment](pitch/PLAN.md) holds the deflection direction and longitudinal period fixed. It asks how far the transverse spacing must change to meet a stricter process target.
- The optical study compares the benchmark approximation with simulations of the entire grating. The effect of turning all eight elements can change sign with color and with the efficiency measure.

This private working tree is under active review. No fabricated devices, foundry approvals or operational performance are claimed. No upstream masks are bundled.

## Sources

The [public library](https://github.com/invrs-io/leaderboard/tree/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library) credits M. F. Schubert and identifies designs initialized from [Chen and colleagues](https://www.nature.com/articles/s41467-023-38185-2). See the [challenge definition](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py) and [evaluation method](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/src/invrs_leaderboard/utils.py#L244-L259). Prior [manufacturability work](https://pmc.ncbi.nlm.nih.gov/articles/PMC11267437/) already addresses neighboring elements. Our question is what can be certified with the original shapes and order.

# O4b. Leaderboard settings

20 December 2026, 21:50 UTC. The [evaluation override](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/src/invrs_leaderboard/utils.py) uses 11 wavelengths, 450 through 650 nm at 20 nm intervals, approximately 300 terms and double precision. This is different from the three-wavelength gym default used in O4. Repeat the same four masked-cell calculations and O4 tolerances with the published evaluation settings. Use refractive constants from the original CSV and Malitson model. Record all individual efficiencies and the selected rotation, preserving previous calculations.

Budget 1,200 CPU seconds across four checks, with one CPU and up to 1.8 GB. First compare row 24 and its independently solved quarter turn. If maximum error exceeds 0.001 in either, complete the remaining controls but avoid using O4b for a general optical ranking until the source of mismatch is found.

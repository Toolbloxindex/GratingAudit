# Transverse pitch experiment

Protocol dated 20 December 2026 UTC, before evaluating any pitch beyond 400 nm. This is new geometric analysis of a known finite collection. We have already seen the fixed-pitch per-layout optima and identified the nine hard cases. No new sample or optical validation is implied.

## Question

For a fixed longitudinal pitch of 400 nm, can a designer recover spacing by enlarging only the transverse period? This keeps the longitudinal 3,200 nm repeat of the eight-element grating. A uniform increase in both dimensions would change the intended grating angle at normal incidence. The unmodified, narrower layout is preferable if it meets the gap.

At normal incidence with transmitted light in air and the shortest evaluated wavelength 450 nm, any nonzero transverse diffraction order has transverse wave number at least 2π/Py. If Py < 450 nm it exceeds the transmitted wave number. This condition makes no statement about reflected substrate orders, oblique light or transmission efficiency. See the [two-dimensional grating equation](https://optics.synopsys.com/hc/en-us/articles/360034394354-Grating-projections-in-FDTD-overview).

## Locked sweep

1. Use the same binary designs from the pinned 42-file leaderboard. Exclude the six fractional designs and keep the three development indices 0, 24 and 27 separate. The primary panel consists of the nine held binary layouts which failed to meet their declared local spacing as a downstream intercell clearance, even with arbitrary quarter turns. Report the other high-target controls too.
2. Keep the eight shapes unchanged, including pixel width and order. The horizontal cell pitch is fixed at 80 pixels. Consider all transverse integer pitches from 80 through 89 pixels (400 to 445 nm). A larger pitch is outside the experiment. Require at least 6 blank pixels on each side per cell. The lower-left origin can shift by integers subject to these margins. Distance is the minimum Euclidean distance of the closed unions between *different* cells including neighboring and periodic copies. Equality at the threshold is legal.
3. Compute the smallest viable pitch for each of the following classes. No claim is made that the optical score stays invariant under the pitch change.
   - Uniformly pad the row with the supplied orientations, or with a global quarter turn. Translate the row as a whole only.
   - Permit independent half turns and a common quarter turn. Keep each element at the same transverse displacement, allow independent horizontal shifts up to two pixels either way.
   - Permit independent half turns and a common quarter turn with arbitrary legal two-dimensional integer shifts. This is the primary proposal.
   - Optionally diagnose arbitrary quarter turns. This is a looser upper limit on feasibility.
4. Test every pitch for which monotonicity is not justified. For a fixed placement, increasing transverse pitch adds empty rows between images, so distances to neighboring vertical copies cannot decrease. Keeping the same lower-edge displacements remains legal and same-row gaps are unchanged. Accordingly binary search for first feasible pitch is valid. Validate each claimed placement with an independent explicit distance test, and reject a smaller pitch as infeasible. Include self-copy limits and the number of changed cells. Cross-check at the old pitch against the existing independent programs.
5. The primary proposal merits an optical follow-up if it recovers at least four of nine and enables at least two more than the better simple method at the 445 nm ceiling. A failure stops that added-complexity claim. If a simple method meets the first condition, investigate it in its own right. No free choice of a more generous pitch or a different comparison afterwards.
6. Negative controls include a fully blocked repeated strip, an interior gap that padding cannot fix at a fixed orientation and a case that becomes feasible exactly at equality. Compare to enumeration on at least 20 small varied instances. A disagreement invalidates the affected result until resolved and recorded.

Local CPU only. One thread, 1 GiB working memory and 45 CPU minutes. The primary cost is measured in CPU seconds. Track peak memory, calibration checks, failures and witness distances. No paid resources. Primary inputs are the [pinned public list](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library/leaderboard.txt). A geometric success only justifies a field calculation with the changed pitch and correct dispersion.

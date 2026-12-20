# Can extra transverse spacing save the original shapes?

**Yes for eight of nine difficult examples under the stated geometry.** Four recovered with padding and at most one common rotation. Four more needed a combination of small shifts or half turns. Moving the elements freely in two dimensions recovered no additional examples and never reduced the first feasible pitch at common orientation parity. The planned reason to use the more complex search failed.

The nine are the previously identified spacing failures in the 33 binary layouts held back from development. They are a known finite group, all from one public collection. The spacing target is copied from each file's local, nonperiodic rule and applied between every pair of distinct cells. A designer must decide whether their process actually needs this. All already meet the standard 60 nm clearance. The source [leaderboard](https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library/leaderboard.txt) makes no claim that the file's individual targets transfer to the repeated assembly.

## Minimum transverse pitch in nanometers

The column labels describe how much change was allowed. A dash means infeasible at every permitted pitch from 400 through 445 nm in steps of 5 nm. Preserve all eight shapes, sequence, a 30 nm margin in each cell, and longitudinal repeat of 3,200 nm in every case.

| Role | Source row | Target gap | Padding | Small shifts | Full shifts | Free turns |
|---|---:|---:|---:|---:|---:|---:|
| Hard | 11 | 120 | – | 440 | 440 | 440 |
| Hard | 13 | 80 | – | 420 | 420 | 420 |
| Hard | 14 | 120 | – | 430 | 430 | 430 |
| Hard | 16 | 100 | 430 | 430 | 430 | 430 |
| Hard | 17 | 100 | 420 | 420 | 420 | 420 |
| Hard | 25 | 100 | – | 420 | 420 | 415 |
| Hard | 26 | 80 | 420 | 420 | 420 | 420 |
| Hard | 32 | 100 | 410 | 410 | 410 | 410 |
| Hard | 40 | 100 | – | – | – | – |
| Control | 15 | 80 | 420 | 400 | 400 | 400 |
| Control | 21 | 80 | 400 | 400 | 400 | 400 |
| Control | 31 | 80 | 420 | 400 | 400 | 400 |
| Control | 36 | 80 | 420 | 400 | 400 | 400 |
| Development | 24 | 120 | – | – | – | – |

All 22 remaining binary examples already pass at 400 nm. Rows are numbered from zero. The first column of results permits the same quarter turn for all eight or no turns. The second additionally allows each cell its own half turn and up to 10 nm displacement along the row. The third allows any legal displacement on the 5 nm lattice while keeping the same orientation parity. In the last, each shape can turn independently in multiples of 90°. These changes can all affect optical efficiency. The prespecified ceiling, assumptions and criterion are in the [locked protocol](PLAN.md).

For an air output and normal incidence the kinematically permitted +1,0 beam retains its angle when only the transverse period changes. The device may send a different amount of light there. The change alters interactions, fill fraction, the substrate channels and the proximity of grazing orders. It also changes physical dimensions if row count is held fixed. No fabrication result or optical equivalence follows from these tables. The geometric [distance proof](../continuous/README.md) at the original 400 nm pitch further explains why a periodic morphology test can give a different answer.

## Replay

Python 3.12.14, NumPy 2.5.5, SciPy 1.18.1 and psutil 7.2.2 were used. From the repository root, in a clean virtual environment, run

~~~sh
python -m pip install numpy==2.5.5 scipy==1.18.1 psutil==7.2.2
python -B pitch/test_solver.py
python -B pitch/sweep.py --fetch --check
~~~

The last command obtains the 36 binary public files only as needed. It verifies both the raw file and decoded binary mask against [the pinned manifest](panel.json). For an existing folder of numbered source files pass --cache DIR instead of --fetch. If the [continuous certificates](../continuous/README.md) are already set up, pass --cache continuous/raw. To stop after reproducing the original pitch optima add --fixed-only. Do not use Python's -O option. Checks rely on assertions. Unmodified results can never be overwritten by a default invocation.

The [summary](summary.json) and [full witness ledger](witnesses.json) are deterministic. [Measured cost](cost.json) includes the old pitch controls and all 1,440 new settings. This run took 35.42 CPU seconds and 36.10 elapsed seconds after inputs were loaded. Peak process memory was 75.3 MiB. No accelerator was used. Of 1,440 decisions, 1,179 have explicit placements. The counts at all ten heights combined are 272, 302, 302, and 303. These are configuration counts, not independent samples.

## Interpreting a witness

The ledger contains one record per source row and, under each of pad, slide, tied and free, one placement per feasible height. The order of the eight triples is the original library order. A triple [q,x,y] means apply numpy.rot90 to that cell q times, then translate by x and y pixels. Array axis zero is longitudinal. Positive y shifts away from the lower-index boundary. The extra rows are on the high side. Each occupied pixel is a closed square of side 5 nm.

For cell i, distances_sq gives four squared distances in pixel units. These are to the cell's own upper copy, then to the following cell in the lower, same and upper row. The final index wraps longitudinally. Multiply the square root of the smallest value by 5 for nanometers. The fields moved and translated count entries differing from the original triples and entries with nonzero displacement. A witness proves feasibility. Its number of changed cells is not minimized and a common shift has no geometrical effect. The self bounds refer only to the same-cell vertical repeats. Read them as ceilings, never as a complete feasibility check.

## Why the decision procedure is exact on the grid

1. For a fixed quarter turn, the margins give each cell one allowable integer x interval and one y interval. The distance to the cell directly above depends only on the chosen orientation and pitch. Compute this for every occupied x strip paired with every other occupied x strip. A failing turn is unusable.
2. Every other possibly limiting pair is in adjacent longitudinal cells. Skipping an intervening 400 nm cell would exceed every tested gap. For a fixed relative transverse shift and two occupied y strips, use the closest periodic y image. Its vertical separation is the circular row-index difference minus one, bounded below by zero. The horizontally closest pixels are the last occupied square of the left strip and the first occupied square of the right strip because their x windows do not overlap. If vertical separation v is less than required gap g, the necessary horizontal clearance is the integer ceiling of √(g²−v²). Convert this into a lower bound on the right cell's shift minus the left cell's. The largest such lower bound over strip pairs exactly represents that edge.
3. For each fixed first orientation, y and x, walk through the eight layers of the cycle. At a state (orientation, y) the smallest reachable x is enough. A smaller x weakens every outgoing lower bound. Keep the lesser required x across predecessors, clip to the state's lower margin and discard if above its upper margin. The closing edge must reconnect to the initial x. Increasing the initial x cannot reduce the required closing x, which justifies skipping provably too-small starts. Backtracking gives a witness.
4. An independent geometric calculation forms exposed vertices of the occupied squares and checks the four periodic neighbors for each cell. At integer offsets, two disjoint unions of grid squares always attain their shortest separation at vertices, including parallel faces. Self copies farther than one row and all more distant columns are irrelevant to these thresholds. The program checks every accepted witness and every tested height, the prior optima and the next squared-distance value above each one. The unit tests also enumerate all placements on small grids, including deliberately impossible strips and a threshold attained at equality.

The independent reviewer committed to an alternate calculation before seeing this ledger. The two programs agree on all 144 first feasible heights or infeasibilities and all 1,440 individual decisions.

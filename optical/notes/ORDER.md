# Can rearranging the elements rescue the spacing?

The downstream spacing target is a separate engineering choice. A 30 nm empty frame on either side keeps every intercell distance at least 60 nm. Row 26 declares 80 nm locally. In the supplied order, its largest attainable direct gap is only \(5\sqrt{200}\) nm, about 70.711 nm. Unlike the cases limited by each element's distance to its own next periodic copy, this obstruction involves adjacent elements. A different sequence might remove it. That change can alter both the isolated optical score and the true coupled fields.

## Why one set of eight cell responses is enough for the local test

For a fixed wavelength and input handedness let \(c_j,d_j\) denote the two complex, power-normalized coefficients transmitted into the same and opposite circular polarizations by element \(j\). A quarter turn preserves \(c_j\) and negates \(d_j\). Write \(p\) for the ordering, \(s_j\in\{-1,+1\}\) for the orientation signs, and \(v_j=\exp(-2\pi i j/8)/8\). The isolated-cell approximation gives the power into order +1 as

\[
 A(p,s)=\left|\sum_j v_j c_{p_j}\right|^2
       +\left|\sum_j v_j s_j d_{p_j}\right|^2 .
\]

By Parseval's identity its total predicted transmission is

\[
 T=\frac{1}{8}\sum_j \left(|c_j|^2+|d_j|^2\right).
\]

This quantity is independent of both the permutation and the signs. The local relative efficiency is \(A/T\). All formulas apply separately to the 22 pairs of wavelength and handedness. They follow the [benchmark's Fourier calculation](https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py#L124-L169).

Negating all signs leaves the answer unchanged. Shifting the entire row cyclically gives the same phase factor to both complex sums, preserving power. Set element zero first and fix the eighth sign. This leaves \(7!\cdot 2^7=645{,}120\) order and orientation choices. The two reductions preserve feasibility because the row repeats and the placement solver allows a common quarter-turn. They do not identify physically equivalent coupled masks in general.

## How to compare choices fairly

For each of 5,040 cyclic orders, the local selector takes the orientation index with the greatest **mean** relative efficiency. Its reported score is then the **minimum** relative efficiency for that index. The O9 test restricts the primary comparison to those selected indices. It keeps both the best optically selected permutation and the best optically selected single swap that can actually achieve the requested additional clearance. All 28 single swaps are considered. The original, unchanged ordering and the best ordering without the extra spacing rule are controls. The alternative analysis lets the choice of orientation maximize the worst channel directly.

Spacing is decided on the exact integer lattice, using the [placement formula](CLEARANCE.md). Edge feasibility tables can be cached by element identity and orientation because the target distance is fixed. For each reported winner, the test recomputes a full maximum with the ordinary optimizer, verifies a feasible witness by direct distances, and measures periodic imageruler separately. The public benchmark only scores isolated coefficients. A ranking under this approximation cannot establish a full-device power improvement.

Row 26 was chosen because of its geometry. A separate reviewer had already found that swapping a neighboring pair can fix its intercell gap. The valid comparison is how much optical performance survives that requirement and whether all permutations materially beat the best simple swap. This one selected row does not establish a general recovery rate. See [the dated O9 protocol](../runs/Optics/O9.md).

## A shorter list of exchanges

For any two opposite positions \(j\) and \(j+4\), exchanging their elements and rotating both by 90° supplies two signs to the converted component. For an odd order \(m\), the position change contributes \(\exp(-i\pi m)=-1\), and the quarter-turn also contributes −1. Their product is one. All converted odd-order amplitudes are preserved, up to a common sign if the reference orientation bit is normalized. The conserved component has no such cancellation. Its change at order +1 from exchanging one pair is \(2v_j(c_{j+4}-c_j)\).

All four pairs can be exchanged independently. Complementary subsets differ by a half-period cyclic translation and a common change of orientation. This leaves eight representatives in the isolated model. The [O9a protocol](../runs/Optics/O9a.md) tests whether the resulting power tradeoff is small in this specific library. The identity alone cannot guarantee either the required spacing or good coupled optics.

## A row-specific feasibility test

The [geometry prediction](../runs/Optics/O9_geometry.md) for row 26 can be checked without any optical field. Elements 6 and 7, numbered from zero, are the only ones whose vertical repeat distance would fall to 60 nm after an odd number of quarter-turns. They must therefore have matching parity in the selected index. A common turn can then make both even. If they are adjacent in either direction, the greatest possible squared clearance in 5 nm pixel units is 200, even after independent half-turns and legal integer shifts. They need 256.

With those two elements separated, every neighboring pair contains at least one of the smaller elements. The smaller elements have at least 26 spare horizontal pixels in every orientation. Center each by its bounding box. Thirteen empty pixels on either side, combined with at least six for a wide neighbor, guarantee at least 19 pixels or 95 nm of horizontal clearance. Vertical copies meet the target in every admissible orientation. This gives a necessary and sufficient test for the requested 80 nm spacing on this particular source.

Of 5,040 cyclic orders, 3,600 keep the two large shapes apart. Each of these has 64 orientation classes with equal bit parity on the two shapes. That leaves **230,400 feasible order and index combinations**. The stricter local selector chooses only one index per order. The [independent verifier](../optics/order_verify.py) uses the simple predicate and evaluates every optical order by direct FFT, without dividing by the shared Parseval denominator used in the original search.

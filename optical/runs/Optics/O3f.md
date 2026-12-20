# O3f. Orientation classes and optional mirror constraints

20 December 2026, 22:51 UTC. Follow-up to the exploratory O3e analysis. A published binary file stores unturned shapes. The optical evaluator can select a rotation index among 128 representatives. The 13 held binary libraries with per-cell spacing targets above 60 nm contain nine with certified impossibility under any orientation or integer shifts. Those nine remain impossible under every optical selection. For the other four, enumerate all orientation classes before comparing with numerical local optical selectors. Do not solve held coupled fields.

For every rotation index from 0 to 127, apply 90° to each cell whose least-significant-first bit is set. Both a common extra quarter-turn and independent half-turns preserve the isolated normal-incidence score at that index. Check exact target feasibility with each of the following restrictions.

1. The representative alone.
2. Either common quarter orientation.
3. Independent half-turns in either common orientation.
4. Also permitting x shifts.
5. Also permitting arbitrary x and y shifts.
6. As in 5, with each original centered reflection maintained in its own co-rotating coordinate frame.
7. As in 5, but demanding literal fixed-axis reflection from each source JSON on the final masks.

The reflection restrictions are diagnostic sensitivities. The upstream density metadata describes an optimization parameterization, not a requirement on every assembly. Maintain the 30 nm frame, occupied pixels, cell sequence, pitch and rotation rules. Verify each positive witness by direct corner distances. Check unconstrained results against the O3c certificates, and exact centered mirror test against direct array equality. Save all decisions, representative witnesses and hashes. Stop at 300 seconds, one CPU thread and 750 MB. No new source or field data.

For groups with selector-dependent feasibility, run O3g using the public FMMAX evaluation settings and compare the selected class to its corresponding stored representative. Use all thirteen rows if needed to identify the relevant primary and control counts. A library with a numerical metric discrepancy beyond the O4b tolerance of 0.001, or a gap between the top two average relative scores below 0.00002, is ambiguous. For those rows report the range over all representatives and count no newly recovered case without a separate confirmation. Reference scores do not settle an index tie.

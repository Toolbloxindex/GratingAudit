# Selection checks before any new coupled power result

The initial dependency check stopped before calculation because FMMAX 1.7.1 reports its module version as v1.7.1. Commit 3f18224 accepted this prefix without changing the installed version or any numerical routine.

During orientation selection for row 11 the independent geometric check rejected the first proposed repair. The new selection routine had passed a distance to the edge helper which accepts a squared distance. The original pitch sweep already passes a squared distance and remains unchanged. The selector now supplies the required squared distance and rechecks *every* feasible orientation against the vertex oracle. No coupled results for either library had been inspected or even computed.

The first row's 88 single-cell field calculations were complete before the assertion. The checkpoint digest was 6696d5299a70664d6c6d58667da9f8c4daab0f69513c39bb43bca45e1c10bea4. Reuse that exact checkpoint for the initial recovery only. Other runs can recompute it from the pinned input. The CPU and elapsed totals sum the field stage and the final selection, omitting failed-start overhead and the pause for correction. The choices, criteria, and optical controls remain as in [the plan](PLAN.md).

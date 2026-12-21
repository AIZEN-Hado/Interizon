# Sequential experiment log

1. Base f2b776c. Hypothesis: expanding the mask limit from two to three
features improves three-feature goal success by at least 20 percentage
points over both the original cap and depth-three CART. Run sequence.py
on seeds 2101–2120 with 160 observations. Counts out of 1,280 were 216
for mask2, 1,029 for mask3 and 342 for tree3. Mask3 predicted 8,272
of 8,960 transitions. Test whether limited evidence explains its residual
failures by quadrupling data with identical goals. Expect at least 95%
mask3 success. Controls receive the same trajectory extension.

2. From 1e4c8f5 run python -c "from sequence import *; run('second.jsonl',2101,'triple',640,controls)".
Goals solved by mask2, mask3 and tree3 respectively were 212, 1280 and 425.
The larger sample recovered every mask3 transition on these worlds.
Next test a different Boolean rule on fresh seeds at the small budget.
Hypothesis: mask3 still beats tree3 by at least 10 points on majority.

3. From ed6d008 run python -c "from sequence import *; run('third.jsonl',2201,'majority',160,controls)".
The alternate effect triggers if at least two of three bits are active.
Mask3 solved 656 goals versus 816 for tree3. Reject the advantage hypothesis.
Test a chronological 120/40 train-validation selector on both rules using
new seeds, with refitting on 160 samples. Seek within 5 points of the
better family on each rule without access to the rule name.

4. From a8a1070 run select_effect.py on seeds 2301–2320 with 160 observations.
Selector got 776 vs best 839 on majority and 908 vs best 987 on triple.
It missed the five-point tolerance on triple (6.17 points). Test whether
using four contiguous held-out blocks instead of a single split closes
both gaps to under five points on new seeds. Extra CPU is charged only
to selection, and all models still receive identical observations.

5. From 157ca59 run blocked.py on seeds 2401–2420. Four-block selection
matched the best fixed family on triple (1007/1280 vs 921 single split).
On majority it scored 802 vs 815 single split and 867 tree3. The gap
of 65/1280 is 5.08 points, narrowly missing the descriptive threshold.
Do not infer statistical superiority from 20 worlds. Blocked validation
is offline and uses later training transitions to score earlier blocks.
No evaluation goals enter training. Across all steps, one random walk
trains each world, previous action is supplied, the no-op clears delay,
and exactly 64 goals per seed are evaluated as in MULTISTEP.md.
The run function intentionally creates new output files exclusively.
For reproduction use a fresh scratch copy with outputs moved aside.

NEXT: test selecting by rollout accuracy over contiguous validation
trajectories rather than one-step error. Compare both selectors and fixed
families under identical budgets on fresh worlds, log paired per-seed
differences and uncertainty. If gains fail, isolate prediction errors
on rarely visited states and test better data collection. Continue
sequentially to the next justified experiment and maintain this log.
This remains a simulator study. The broader gates in MULTISTEP.md are open.

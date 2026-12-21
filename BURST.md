# Sequential experiments on persistent faults

15. Initial checkpoint ca02661. Predict that one-bit expansion cannot
correct two-bit substitutions and loses over half its recovery rate on
persistent errors. Use 40 worlds per condition, 160 observations each.
In double, independently toggle two distinct bits with probability 0.2.
In burst, every four transitions draw a single-bit mask with probability
0.2, otherwise zero, and reuse it over the block. The next input always
matches the preceding output. Clean and independent one-bit controls.
Collection sees only corrupted states. Same latent worlds and clean test
goals across policies. Separate actual fixes, damage to correct states,
and wrong-to-different-wrong changes. Do not use truth for inference.

Run python burst.py > burst.jsonl on seeds 6101–6140. The legacy
method fixed 620/1331 single, 0/1339 double (28 wrong-to-wrong changes),
17/1252 burst errors. Damage counts were 2 clean, 12 single, 12 double
and 13 burst. Both failure predictions held.

16. Expand to all masks of weight at most two. Compare constant per-step
penalty with a model charging extra for starting or changing faults.
On seeds 6201–6240 predict >25% recovery on both hard cases, with <1%
of all edits introducing a wrong value when requiring margin 1.5.

Run python mask_path.py > masks.jsonl. With 22 masks, constant penalty
fixed 912/1346 double but 11/1300 burst. Persistence improved burst
to 280, with 51 incorrect edits. A 1.5 margin rejected every burst
edit, and fixed only 38 double. Reject the target. Hypothesis: reducing
continuation cost helps long bursts; lower the margin to recover coverage.
17. On 6301–6340 compare original persistence to a 2.4 entry cost and
0.1 continuation, both with margins 0 and 0.6. Seek >25% burst recovery
and >95% correct proposals. Keep every result.

Run python tune_mask.py > tune_mask.jsonl. The lower-cost rule with
margin 0.6 fixed 564 of 1232 burst faults but damaged 17 good readings
and substituted a different error 51 times. Precision was 89.24%.
It also altered 22 of 6400 clean readings. Reject the joint target.

18. Evaluate planning on fresh seeds 6401–6420. Require >5 points over
both raw guided and a frequency filter on each hard case, and under
two points lost on clean. Compare a conservative consensus that applies
a lower-cost proposal only when original persistence also selects it.
Identical recorded observations and clean goal sets for all conditions.

Run python fault_planning.py > fault_planning.jsonl and python fault_report.py.
20 matched seeds, 1280 goals per condition per method. Filter drops any
(action, change) pair seen fewer than three times. Offline blocked selection
uses the remaining trace, so internal validation folds can differ in length.
All final evaluation goals are independent of repair and training. Consensus
keeps only matching state edits from the original persistence model (zero
margin) and lower-cost model (0.6 margin). Their evidence is correlated.

| Fault | Raw | Frequency filter | Low cost | Consensus |
|---|---:|---:|---:|---:|
| Clean | 1014 | 1006 | 1018 | 1018 |
| One bit | 475 | 590 | 594 | 597 |
| Two bits | 479 | 655 | 676 | 720 |
| Burst | 786 | 786 | 798 | 783 |

Reject general planning superiority. The two-bit consensus advantage over
filtering was +5.08 points (−0.62 to 10.86). Consensus also changed one
correct clean observation. Burst planning barely changed despite repairs.
A constant XOR error cancels from changes inside a burst, so restoring
state values need not alter the change masks that drive prediction.

19. Replicate two-bit comparison against filtering on 40 new seeds,
6501–6540. Require a gain of 5 points and a positive lower bound.

Run python replicate_mask.py > replicate_mask.jsonl. Consensus solved
1461/2560 vs 1354/2560 for filtering, +4.18 points (0.04 to 8.16).
This misses the five-point criterion. Of 1321 corrupted outputs, 564
were corrected. Ten good readings were damaged, and fifteen wrong readings
were changed into different wrong values. The 95% intervals throughout
are exploratory paired seed bootstraps (10000 samples). Do not treat
the barely positive bound as strong evidence.

## Implementation and resume point

For each state maintain a candidate error mask of Hamming weight 0, 1 or 2.
The starting state is fixed clean. A proposed transition receives
log(0.25 + observed count of that change under the pending action).
A nonzero mask costs stay plus entry if different from the prior mask.
Defaults are 0.45 and 2.55. Forward and backward maximum scores give
the best full-path score constrained to each mask at each time. Edit
only if the top two scores differ by more than the threshold. This
margin is not a probability. Local abstention can splice paths. Runtime
and the current vectorized storage are O(T M²) with T steps and M=22.
All outputs are hypotheses for temporary training. Never rewrite the
journal. For diagnostics use python -c 'from burst import summary;
summary("tune_mask.jsonl")' on one line. The solved column is unused
for state-only screening. For replication use python -c 'from replicate_mask
import *; compare(list(map(json.loads,open("replicate_mask.jsonl"))),
[("consensus","filter")])' on one line.

NEXT: vary action delays. Test whether a learned pending-action queue
can outperform a fixed previous-action assumption with matched budgets,
clean trajectories first, then observation noise. Keep simple filtering
as the default control. Revisit integrated memory and long-horizon
language evaluation per MULTISTEP.md. Log and commit each outcome before
starting the next experiment.

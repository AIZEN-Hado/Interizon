# Learning delayed effects
20. Starting at 1b6b7c2. Six controls each toggle one unknown bit after
a fixed but unknown lag of 1, 2 or 3 ticks. Two controls per lag. Seventh
control is idle. Simultaneous effects combine by XOR. State starts at zero.
Fit on one random walk per world, predict 64 independent length-12 walks
per seed without feedback. Require at least 90% exact terminal states,
compare with forced lag 1 and independent per-bit assignment. The queue
model knows each control owns a distinct bit but not the permutation,
lags or their frequencies. This is a deliberately favorable simulator.

Run python lag.py > lag_clean.jsonl. Seeds 7101–7140 at 160 observations.
Both flexible estimators recovered 240/240 action-delay pairs and 2560/2560
endpoints. Forced lag 1 recovered 80 pairs and 340 endpoints. No evidence
that the assignment constraint helps here.

21. Reduce data to 32 observations and add independent one-bit flips in
20% of recorded states. Test the two factors separately and jointly.
Expect assignment to help under joint stress. Same 40 new seeds across
conditions. Keep test walks clean. Labels and test trajectories are
never used by the estimators.

Run lag_stress.py with arguments 32 0, 160 .2 and 32 .2. Independent
and constrained endpoint counts were 2506/2543, 2560/2560 and 2344/2516
respectively out of 2560. A single bad reading affects two adjacent changes.
22. Compare cumulative state matching to local differences with the same
assignment constraint on 100 fresh 32-step worlds at 20% corruption.
Aim for two points over local matching and replicate the assignment gain.

Run lag_repeat.py, seeds 7301–7400. Queue beat independent by 5.72 points
(95% paired seed bootstrap 2.89 to 8.84). History beat queue by 1.52
(0.50 to 2.77), below target. History selected all six pairs in 94/100
worlds and solved 6322/6400 endpoints. Implementation now also emits history
when rerunning earlier scripts. Their three original methods are unchanged.
23. Test the structural assumption. Each scheduled toggle also flips a
secondary bit if a third bit in the preceding state is active. Expect
both endpoint scores below 50%, even with 160 clean observations.

Run bench(7501,160,0,True). Local assignment identified every action-delay
pair but predicted only 469/2560 endpoints; history achieved 154. Delay
recovery alone is insufficient.
24. Retain local assignment and fit secondary effects to residual changes
using each possible scheduled event and state bit as a conjunction.
Compare a depth-two tree on the same information. Require >80% endpoint
accuracy on fresh clean worlds and repeat under 20% training corruption.

Run lag_residual.py. Seeds 7601–7640. With secondary effects, both
learners achieved 2560/2560 clean endpoints. Under 20% noisy training
the residual conjunction model got 2517/2560 vs tree 2404 and local
queue 477. Without secondary effects the noisy queue got 2560, rule
2532, tree 2377. The rule search contains the true interaction form.
25. On 40 fresh worlds, change delays after 80 training steps by cycling
all lags. Test walks begin with empty queues after the change. Compare
full history, fixed recent 40 steps, and decayed error weights. Predict
recency helps under drift but loses on stable controls. Primary effects
only, 20% state noise. Keep the drift boundary hidden from the models.

Run lag_drift.py, seeds 7801–7840. On 2560 endpoints per condition,
full history, recent and decay scored 2560, 2554 and 2553 on stable
worlds. With drift the same methods got 1458, 2524 and 2553. Lag
selection changes at response time, even for in-flight actions. The
20-step half-life was fixed before the run. The endpoint is the state
at step 12, without clearing remaining actions. No claim of natural
language transfer or real-world causal identification follows.

## Implementation

The learner forms a binary feature for each action and possible lag,
using only past actions. Mismatch counts compare each feature against
each bit of consecutive state differences. Independent selects per bit.
Queue minimizes the sum of mismatches over a one-to-one assignment after
minimizing over delays per action-bit pair. History instead compares the
running parity of each feature with observed state from a known zero start.
These routines take O(T L D² + D³) time with T steps, L possible lags and
D action bits. The reference uses O(T L D²) space for broadcast comparisons.

For context, fit the remaining error per bit with zero or one conjunction
of a scheduled toggle and preceding state bit, minimizing mismatches. This
enumeration costs O(T D³). The comparison tree predicts each error bit
from the same event and state inputs. Rollouts use predicted states only.
The 4096-row joint table is exponential in bit count. This is a synthetic
test harness separate from the journal, not a scalable general planner.

## Reproduce

    python lag.py
    python lag_stress.py 32 .2
    python lag_repeat.py
    python -c 'from lag import bench;bench(7501,160,0,True)'
    python lag_residual.py
    python lag_drift.py
    python -m unittest -q

Preset seeds and raw JSON lines are included. Outputs contain counts.
Absolute scores across different seed batches should not be compared
as paired effects. Within each trial all methods receive the same data.

NEXT: test jitter within actions and random delay shifts away from the
midpoint, including variable-duration intervals. Compare decay to a
learned change detector on matched seeds. Evaluate plans that require
all pending effects to settle. Then test integrated temporal memory
and independent conversation benchmarks per MULTISTEP.md.

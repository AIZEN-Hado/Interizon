# Observation robustness

10. From 63257ac. Hypothesis: guided collection retains a positive
paired advantage over balanced sampling under either input or outcome
corruption. New worlds 5101–5120, 160 transitions, 64 identical clean
goals per world. Independently per step, with probability .20 toggle one
uniformly sampled bit in the input or outcome reading. Same fault stream
across policies and channels. Physical state is never corrupted.

Run python noisy.py > noisy.jsonl. Correct goals out of 1280 for
guided vs balanced were 995 vs 887 clean, 705 vs 717 input and 716 vs
714 output. Paired 95% bootstrap differences were +0.31 to +15.94,
−8.98 to +7.27 and −6.48 to +6.80 points respectively. Reject a
robust advantage. Next: use redundant readings of the same state on
adjacent transitions. Select the more consistent endpoint stream without
knowing which one was corrupted. Require 5 points over uncorrected guided
learning on both fault types and compare against corrected balanced.
Test an uncertainty fallback that discounts visits if competing effects
are common. Fresh seeds 5201–5220.

11. Run python reconcile.py > reconcile.jsonl. For offline training only,
reconstruct two continuous paths, each retaining one channel and filling the
missing boundary from the other. Select the smaller sum of nonmodal changes
by pending action. This uses all training observations before internal model
selection. Only independent clean planning tests measure generalization.
Input 989 vs 782 (+16.17 points); output 991 vs 764 (+17.73). The lower
paired bounds exceed five points. Corrected balanced and confidence-weighted
guided are statistically unresolved vs corrected guided. This design assumes
one intact stream. Next test both corrupted, with independent or perfectly
shared errors. Compare global stream choice with local dynamic programming
over alternative readings, expecting over five points improvement against
raw guided in independent noise and no advantage against shared noise.

12. Run python path_repair.py > path_repair.jsonl. Independent errors
have separate 20% single-bit fault streams. Shared errors copy each
observed output into the next input. For a proposed path z, maximize
sum log(0.25 + C[p,z_i XOR z_(i+1)]) by dynamic programming, where
C counts raw changes per pending action. Each intermediate value is
restricted to the two adjacent readings. Endpoints stay fixed. This
is a heuristic score using the training trace itself, not calibrated
likelihood. With at most two candidates per step, time and space are
linear in trace length. Path vs raw: 776 vs 480 (independent), 507 vs
507 (shared). No evidence for guided over balanced after path correction.
Next: test allowing unobserved one-bit neighbors at a penalty on fresh
shared-error worlds. Require over 5 points improvement, under 2 points
degradation on clean worlds. Measure collateral edits against hidden truth.
No proposed value may enter the authoritative memory log.

13. Run python shared_check.py > shared_check.jsonl. Fresh seeds 5401–5420.
Include one-bit neighbors with a 2.5 log-score penalty. On shared faults
the gain was 15.86 points, but 10 originally correct outputs were damaged
and 333 corrected. Even one edit on clean inputs coincided with an 11-goal
loss (−0.86 points; interval −2.58 to 0). Clean noninferiority unresolved.
Next compare a stricter 4.0 penalty against 2.5 and raw control at new
seeds, targeting fewer harmful edits while retaining >5 points improvement.

14. Run python strict_check.py > strict_check.jsonl. Fresh seeds 5501–5530.
Use python robust_report.py for all five comparisons. Each simulation
block uses identical budgets and paired goals. The reported difference
intervals are 95% percentiles from 10,000 paired world-level bootstrap
resamples. They are exploratory, without adjustment for multiple testing.

| Training readings | Method | Solved / 1920 | Corrected states | Damaged states |
|---|---|---:|---:|---:|
| Shared errors | Raw | 768 | 0 | 0 |
| Shared errors | Penalty 2.5 | 1071 | 501 | 6 |
| Shared errors | Penalty 4 | 822 | 67 | 1 |
| Clean | Raw | 1466 | 0 | 0 |
| Clean | Penalty 2.5 | 1463 | 0 | 4 |
| Clean | Penalty 4 | 1466 | 0 | 0 |

Reject the stricter rule as a general solution. Its +2.81 points missed
the target. Penalty 2.5 gained 15.78 points (9.48 to 21.72), but still
damaged correct evidence. Corrections are temporary training hypotheses.
Counts compare 4800 observed outputs per condition per method to simulator
truth only after inference. Wrong-to-wrong edits are neither fixes nor harms
in this definition. Error injection matches the one-bit neighborhood, so
no broader fault tolerance follows. No evaluation goals inform repair.

NEXT: test two-bit errors and temporally correlated bursts on new seeds,
including clean controls. Estimate path ambiguity and test abstention
prior to fitting. Compare with an equally budgeted simple robust learner.
Then test variable delays and the integrated persistent-memory gates in
MULTISTEP.md. Commit each result before beginning its successor.

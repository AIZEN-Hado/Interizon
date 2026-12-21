# Experiments after 7415e33

6. Hypothesis before running: six-step validation improves final goal accuracy
by at least three percentage points over one-step selection on both rules.
Use identical 160-step histories, candidate fits, goals and splits. Compare
the trailing 40 transition split and four offline contiguous folds on
40 fresh seeds per family. Bootstrap paired differences across worlds.

Rejected. Run python rollout.py > rollout.jsonl then python report_rollout.py.
Six-step forecasts feed each predicted state into the next step, using
the recorded actions, resetting every six steps within each validation
fold. Every wrong intermediate state counts, including the last short
segment. For majority, six-step minus one-step was −3.95 points on the
single split and −0.70 on blocked validation. For triple the changes
were −1.13 and −1.68. See report for 95% seed bootstrap intervals.
Keep blocked one-step. The two families share seeds. No pooling.

7. Is unseen state/action coverage limiting accuracy? Compare errors
between previously seen and never-seen (state, prior action) pairs
on all 448 inputs per world. Use seeds 3201–3220. Expect over half
of all errors on unobserved pairs. Report denominators too.

Run python diagnose.py. Majority errors were 1093/6358 unseen vs
39/2602 seen. Triple errors were 799/6383 unseen vs 25/2577 seen.
This is an association. Next test whether targeted coverage beats
both random walks and uniform action counts by at least 3 points
on both families with 160 transitions. No access to true next state
until after selecting the current action. Seeds 3301–3320.

8. Run python collect_walk.py > walks.jsonl. The guided walker balances
action counts plus four times visits to the anticipated next state paired
with the proposed action. Forecast the state using the most frequent
observed change for the pending action. Same blocked selector and goal
sets for all. Majority: 1044 guided vs 896 balanced vs 818 random out
of 1280. Triple: 1194 vs 1138 vs 996. Guided minus balanced 95% paired
bootstrap intervals: majority +5.00 to +18.59, triple −0.47 to +9.45.
Point targets passed but replication needed.

9. Test 40 unseen worlds with independently randomized Boolean tables
and trigger features per action. Compare guided to balanced and a simpler
current-state visit penalty. Expect both paired intervals to exclude zero.

Run python random_rules.py > arbitrary.jsonl. Each action has a primary
toggle, a secondary toggle and three other trigger bits. Each secondary
toggle uses a uniformly sampled nonconstant truth table. Out of 2560
goal attempts the counts were 2029 guided, 1839 balanced and 1861 current.
Differences vs balanced and current were +7.42 and +6.56 percentage
points (95% paired world bootstrap +2.03 to +12.85 and +2.07 to +11.41).
Mean distinct inputs visited of 448: 150.775, 133.475, 136 respectively.
These results support guided exploration only on these small deterministic
one-step-delay simulations. All models relearn from scratch per world.
No real conversational evidence or end-to-end comparison is implied.

Recompute the reports with

    python -c 'from collect_walk import *;report(list(map(json.loads,open("walks.jsonl"))),[("guided","random"),("guided","balanced")])'
    python -c 'from collect_walk import *;report(list(map(json.loads,open("arbitrary.jsonl"))),[("guided","balanced"),("guided","current")])'

NEXT: test robustness to independently corrupted training observations
on fresh random rules. Keep true trajectories and evaluation clean, match
observation noise streams across policies, distinguish input and outcome
corruption. Test whether noisy modal predictions break the advantage and
whether uncertainty-aware fallback helps. Then test variable delays and
resume the integrated memory and longitudinal language gates in MULTISTEP.md.

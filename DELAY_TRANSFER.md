# 140. Durable episode memory for returning and drifting delays

The natural-language branch failed to establish cumulative gains
and has exhausted the independently available update slice. As a
separate and controlled planning test, transfer episode-specific
delay estimates across returning and drifting conditions. Earlier
experiments 25–31 tracked changes within one long training stream.
This benchmark tests cross-episode retrieval, with equal early
probe budgets, versioned memory and out-of-distribution changes.

Freeze seeds 14001–14040. Six archived episodes each provide 96
random actions within one of three rotating delay regimes. Each
evaluation episode starts with an empty queue and 18 fresh probes,
with 10% training observation corruption and issue-time jitter.
All methods get the same known permutation from actions to bits,
which isolates transfer in delay estimation. The model independently
estimates delay 1–3 for each action by mismatch minimization. The
same SQLite file carries six archived estimates plus a deliberately
future row excluded by the query. Compare cold, latest-episode
prior, pooled history, best intact archived episode and editable
prototype. The edit objective adds two mismatch units for every
action whose nominal delay deviates from the candidate profile.
All history methods have the same archive. Reopen the database
before each seed's evaluation. There are stable, recurring older,
two-action drift and unseen regimes (at least three differing
actions from every nominal archived regime). Score 64 held-out
12-step rollouts and 63 distinct goal masks per regime and seed.
Planning orders required actions by decreasing estimated delay,
scores at tick 5 and checks all eventual goals. Actual actuator
jitter is shared across methods, and the true nominal profile is a
diagnostic under stochastic execution.

Prediction. On recurring regimes, the editable episode bank improves
deadline accuracy by at least five points over the best history-free,
recent or pooled control. On partial drift it should improve at least
three points over intact episode retrieval. On novel and stable
regimes it should lose at most two points to the strongest non-bank
control. A bank of whole profiles is only justified if it generalizes
beyond near-perfect recurrence. No action rules, language extraction
or off-policy causal identification are evaluated.

### Result 140
Frozen code b12e436. There were 2,520 deadline attempts and 2,560
rollouts per condition per method. All goals eventually settled
correctly. Deadline successes (stable / recurring / partial / unseen):
cold 2318 / 2269 / 2321 / 2286; recent 2411 / 2233 / 2283 / 2293;
pooled 2375 / 2327 / 2345 / 2307; intact episode
2411 / 2401 / 2306 / 2168; editable episode
2411 / 2390 / 2355 / 2274. The editable bank gained 2.50 points
over pooled on older recurring regimes (95% paired world bootstrap
0.99 to 4.29) and 1.94 points over intact on partial drift
(0.63 to 3.37), both below target. Novel-regime deadline loss against
pooled was 1.31 points (-2.78 to 0). Novel rolled-out endpoint
accuracy also dropped to 1766/2560, below cold 1984/2560. The cost
of a global prototype prior is visible under novel action delays.
Keep exact episode reuse as the recurring-regime control and test
an explicit compatibility gate on held-out seeds.

## 141. Compatibility gate on fresh seeds
Replay the same fixed budgets and four scenarios on seeds
14101–14140. The gate compares the best archived episode's
18-probe mismatch count against cold fitting on those probes.
Use the archive intact up to two excess mismatches, allow edits
through six, and fall back to cold above six. Thresholds are
prespecified here and the fit mismatch is not calibrated confidence.
Use the same cold, latest, pooled, intact and editable comparisons.
Predict that the gate retains stable and recurring deadline accuracy
within one point of intact episodes, gains three points in novel
12-step endpoint accuracy over editing, and loses at most two
deadline points against the strongest non-bank method on partial
and novel regimes. No evaluation outcomes enter the gate.

### Result 141
Frozen code 6c96045. Prediction passes on its point estimates.
Stable deadline change was -.32 points versus intact, recurring
tied intact and beat pooled by 2.26 (95% paired world bootstrap
.75 to 4.05). Partial and unseen deadline changes versus pooled
were -.48 and -.87. Novel 12-step endpoints improved from
1798/2560 to 1974/2560 over edit-only (+6.88 points, interval
2.19 to 11.52). The lower bound is below the 3-point target and
cold remains better on novel endpoints at 2000/2560. Partial
endpoints worsened 2.66 points compared with edit-only
(-4.73 to -.78). This is evidence for compatibility checks in
this simulator, with a measurable partial-drift tradeoff. It
does not establish optimal timing or action transfer.

## 142. Hidden in-flight shift during initial probes
Move from between-episode drift to an unannounced change after
7–11 issues inside the 18-probe window. Already-issued events
retain their old delays. Keep the same jitter, paired goals and
known mapping. Freeze seeds 14201–14240 and stable, partial and
novel switches. Compare full-window and fixed-last-nine cold,
pooled and compatibility-gate controls. An adaptive gate
considers response-time cuts 6, 9, 12 and pays eight mismatch
units for an extra fitted regime. Each cut scores full action
history features, including events issued before the cut.
Predict adaptive gating gains at least two deadline points over
full-window gating on novel switches and loses at most one on
stable worlds. Compare to the strongest suffix control and report
whether the change is detectable before the probe budget runs out.

### Result 142
Frozen code 747b519. The arrival-time adaptive selector chose no
split on any of 120 worlds and exactly tied full-window gating:
2,405 / 2,316 / 2,087 deadlines on stable / partial / novel.
On novel drift, fixed-suffix pooling reached 2,184/2,520 and
cold suffix reached 1,563/2,560 endpoints versus 1,103 for the
adaptive gate. Adaptive minus pooled suffix was -3.85 deadline
points (95% paired seed interval -6.51 to -1.11). Both penalty
and arrival-cut representation could contribute to the failure.
The model cannot use the known simulator ordering in which
already-issued actions preserve their nominal delay.

## 143. Issue-time onset search
Freeze fresh seeds 14301–14340, the same probe and goal budgets and
existing full-window and suffix controls. Instead of dividing
response observations, try onset ticks 6–12. For each archived
pre-onset delay profile, predict its queued arrivals, remove those
observed-bit changes, and fit the post-onset delays to the
remainder. At most three delays per action are scored
independently, with one mismatch unit for deviating from the
pre-onset action's delay and two for adding the split. Require
strict improvement over the best separately fitted one-regime
observation error. If no change passes, use the existing gate.
Predict a >=2-point novel deadline gain over full-window gating
and <=1-point stable loss. Report paired differences against
fixed suffix and count detected changes. Compare issue alignment
and penalty effects jointly here; a penalty-only ablation can
separate them later.

### Result 143
Frozen code 0f2837f. Issue-time alignment found four of 40
novel shifts, and zero of 40 partial shifts and 40 stable worlds.
Novel endpoint accuracy improved from 1,104 to 1,159/2,560 against
full-window gating, but deadline accuracy went from 2,097 to
2,086/2,520 (-.44 points, 95% paired interval -1.23 to .08).
Fixed-suffix pooling scored 2,221 deadlines and fixed-suffix cold
1,556 endpoints. Stable and partial deadline and endpoint counts
tied full-window gating. Hypothesis fails. Most cases are unidentifiable
to this detector on 18 probes, or rejected by its objective. This
test cannot distinguish insufficient information from a poorly
calibrated penalty or prototype mismatch. The archive comparison
fixes the action-to-bit map and no feedback from evaluation is used.

## Reproduction and next experiment

Run the Python regression suite. Use the corpus, CPU MiniLM and
CPU extractive reader assets in asset120.json. Run
python verify_followup.py CORPUS DENSE_DIR READER_DIR for original
asset hashes, the independent split checks, two scored-row replays
per natural-language experiment, blinded audit span verification,
and full deterministic replay of 140–143. Use --full to rerun
every natural-language scoring row, with timings excluded.

NEXT 144. Isolate the in-probe shift failure with a predeclared
probe-budget and penalty ablation on fresh worlds. Use 18, 30
and 48 probes with paired prefix windows and hidden shifts;
compare fixed and issue-aligned cuts under equally strong
penalty-only and oracle-cut diagnostics. Test whether earlier
balanced lag-identifying probes recover enough post-shift signal,
then hold the probe budget fixed to validate any training rule.
Keep equal actions, jitter and goal sets across controls and
measure both deadline and endpoint uncertainty by seed. If real
language work resumes, acquire a separate independent update
corpus or declare a reuse protocol. Preserve the sealed LoCoMo
extraction slice. No end-to-end deployment gate passed in this
round. Relevant gates and storage targets are in MULTISTEP.md.

## 151. Budget, balancing and penalty ablation
Resume the pending probe-budget protocol as experiment 151.
Freeze seeds 15101–15132 and stable versus unseen changes at
issues 7–11. In each seed, use paired prefixes 18, 30 and 48
from random or shuffled balanced groups of seven actions.
Within a policy and scenario, methods share the probes, jitter,
noise and test goals. Phase changes keep pending arrivals.
Compare full-window gate, fixed-half-window pooled and cold,
issue-onset search (penalties zero and two with the same
per-edit cost), and a true-cut diagnostic with unknown old and
new delays. Predict that oracle-cut knowledge at 18 probes
beats penalty-two search by >=3 points on novel 12-step
endpoints, and the gap shrinks by half or better at 48.
Test the effect of reduced penalties and balanced probing
separately. Simulator objectives and world-level pairing
are unchanged. The held-out issue clock is fixed as the probe
budget grows, deliberately adding post-change evidence.

### Result 151
Frozen code 78d6732. 32 worlds, 2,048 rollouts and 2,016
deadline attempts per scenario, budget and probe policy.
Oracle-cut endpoint advantage over penalty-two issue search
fell from 13.48 points at 18 to 2.15 at 48 on random probes,
and from 11.33 to 0.49 on balanced probes. The prediction
passes descriptively. Lowering the penalty improved novel
endpoint counts across budgets but caused seven stable false
splits with random probes and 17 with balanced probes at 18.
At 48 balanced probes, fixed-suffix pooling scored 1,817
novel endpoints and 1,895 deadlines, versus 1,807 and 1,891
for penalty-zero search. Thus reducing the identifiable-onset
gap did not establish superiority to the best simple control.
The next test changes the onset prior and allows partial drift.

## 152. Later partial and novel changes with a broad onset search
Freeze seeds 15201–15232. Use the same 30/48 balanced prefixes,
but hide changes at issues 20–25, including two-action partial
shifts. Increase the candidate onset interval to any 6 through
n-4, preserving the original penalty variants and adding four.
Keep full-window gate and fixed-suffix pooled and cold controls.
True onset is a separate diagnostic. Predict penalty-two search
reduces stable false splits versus zero and beats half-window
pooling on novel endpoints at 48 by at least two points without
losing more than two on partial shifts. Also compare deadline
success and paired uncertainty. This checks generalization to
different exposure times and a larger multiple-testing burden.

### Result 152
Frozen 3d03899. At 48 probes penalty-two search made two
stable false splits versus 16 with penalty zero. On late novel
shifts the penalty-two endpoint difference from suffix pooling
was -0.59 points (95% world-bootstrap interval -3.71 to
+2.39), missing the +2 prediction. Partial was -1.56 points
(-5.13 to +1.12). Both novel variants made 1,868 deadlines
vs 1,880 for pooling. At the shorter 30-probe budget, zero
penalty improved novel endpoints from 1,034 for strongest
suffix endpoint control to 1,325/2,048, but made nine stable
false splits. Penalty two improved the comparison to pooled
on novel endpoints by +8.01 points (+1.90 to +14.79), while
its 1,748 deadlines trailed cold suffix at 1,761. Use the
simple suffix controls as defaults. Fitting a change point
has possible value under short, late, novel changes, with
objective-dependent regret.

NEXT 155 (delay). Select archived/steady, onset and fixed-suffix
fits by a matched prequential holdout, with source observations
available only after their issue-to-effect delay. Freeze a
third set of regimes with later and recurrent changes, pair the
same action streams, and test stable false selections and
worst-regime deadline and endpoint regret. Audit the short
holdout's instability before considering real task transfer.

## 155. Prequential choice after returning regimes
Freeze seeds 15501–15532 and balanced 30/48 action prefixes.
Stable, permanent novel onset at 14–18, and novel excursion
followed by return at 21–25. Old issued commands retain their
original arrival schedules. For each response in the final
four/eight ticks, fit each candidate only to observations
through the previous response, then score observed change
bits using causal feature history. The forecast assumes the
candidate's last fitted state for all contributing issues,
so a transition boundary can contaminate the holdout.
Select best forecast mismatch, breaking ties in favor of the
steady gate, then refit the selected policy to the whole probe
prefix. Controls use exactly the same traces: steady gate,
fixed suffix cold/pooled and onset search with zero/two penalty.
Predict lower worst-scenario endpoint regret than fixed suffix
pooling and <=1 point stable deadline loss against steady gate.
Report both budgets separately and keep seed pairing. The
simulator provides the action-bit map and independent test goals.

### Result 155
Frozen 7ac6906. The eight-tick prequential selector reduced
worst-regime endpoint regret relative to suffix pooling from
21.24 to 10.35 points at 30 and 4.88 to 4.44 at 48. Its stable
deadline differences versus the steady gate were -.35 and
-.05 points. The four-tick alternative performed better at 30
(8.69 points regret) and worse at 48 (6.93). Eight-tick novel
deadline scores were 1,785 vs 1,784 for pooling at 30, and
1,852 vs 1,863 at 48. This is an objective-dependent point
estimate, not a universal winner. At 48, the eight-tick rule
picked steady or pooled on 24 of 32 novel worlds despite onset
controls leading on realized endpoints. Test a forecast loss
aligned to predicted final state under held-out action
sequences rather than single-response bits.

## 157. Forecast the held-out endpoint change
Freeze seeds 15701–15732, the same paired stable, novel and
returning families, and precommitted balanced actions.
Compare existing one-step holdout selectors against
two/four-response rolled state changes, using XOR over the
forecast segment. Fit before the first response in each
window, using only known commands and authorized prior
observations. Score exact endpoint changes, then use bit
distance to break ties. Holdout windows overlap, so sample
uncertainty by seed, not by individual window. Predict
lower worst-regime endpoint regret than preq8 by at least
one point in either budget and no stable deadline loss
above one point. Compare fixed suffix, issue switch and
steady gate again before changing the default.

### Result 157
Frozen 4a6249f. On fresh seeds, 30-probe endpoint worst
regret was 8.79 points for preq8, 12.74 for width two, and
11.91 for width four. At 48 it was 1.61, 2.83 and 2.54.
Stable deadline differences were all within one point.
The endpoint-selector prediction fails. The 30-probe losses
were most pronounced during returns to an archived regime;
mixing observations from multiple regimes inside the holdout
can still reward a poor final fit. Keep preq8 as an adaptive
comparison and retain fixed alternatives. A future study should
test matched longer post-return holds, not tune widths here.

NEXT (delay). After 157 retain preq8 and fixed suffix
pooling as distinct controls. Freeze a prospective return
regime model with a clean post-return observation block,
pair budgets and compare rollout and deadline regret.
Prioritize independent real transfer data before a general
causal planning claim.

## 176. Posterior arrival planning with matched evidence
Freeze seeds 17601–17632, 18 causal probe issues, known
six-action ownership map and recent, recurrent, partial
and novel latent regimes. Convert mismatch matrices to
a pseudo-likelihood at temperature 1.25. Compare uniform
cold prior and a mixture with 50% mass on noisy archived
profiles. Each archived action prior puts .7 on its stored
delay, .15 on each other. Conditional on a component,
actions' delay probabilities factorize. Use shared
posterior for modal, posterior mean, marginal threshold
assignment, and exact mixture threshold optimization
over legal action permutations. Use a known .10 actuator
jitter mixture and paired simulator outcomes. Score
63 distinct known one-toggle goals with a tick-5
deadline. Predict joint assignment adds at least two
points over the stronger of mode and mean on novel
regimes, and loses at most one point on recent regimes.
Report marginal assignment to test whether correlations
matter. These probe counts do not calibrate the posterior
for general tasks, and the specified action owner
and goal predicates are oracle inputs.

### Result 176
Frozen 774c1eb. On 2,016 novel-regime attempts, joint
assignment scored 1,851, modal posterior 1,848 and mean
1,840. The +2 point prediction fails (+0.15 vs stronger
control). On recent regimes joint reached 1,949 vs 1,939
posterior mean. On recurring regimes mean beat joint
1,940 to 1,931. Joint and marginal agreed in total in
three of four regimes and differed by one on recurrent.
A common deadline with bounded delays may leave little
room for more complex optimization. Test heterogeneous
deadlines against exact same-input controls.

## 177. Multi-deadline assignment with stronger controls
Freeze seeds 17701–17732 and recurrent and novel
regimes. 18/36 probes per scenario, identical scheduled
action realizations and randomly selected per-action
deadlines from ticks 3 through 7. The two probe budgets
receive independent traces, so within-budget comparisons
are paired and across-budget changes are descriptive.
Compare earliest-deadline-first, posterior mean and modal
least-slack ordering, marginal probability assignment,
and exact joint mixture assignment. Keep prior
assumptions from 176 and enumerate only legal permutations
of required toggles. Predict joint improves the best
slack control by >=2 points on shorter novel probes and
improves marginal assignment by >=.5 points. Track how
often assignments differ, including deadline-infeasible
ties. No repeated environment actions or adaptive online
feedback after scheduling.

### Result 177
Frozen 4b8d7f2. Novel 18-probe joint scored 1,894/2,016
vs 1,884 for mean slack, +0.50 points, while marginal
tied at 1,894. At 36 the joint and marginal again tied
(1,909) and exceeded mean slack by 10. One recurrent
18-probe success separated joint from marginal; at 36
they tied. Between 389 and 496 orders differed per
condition, many due to equal or infeasible objectives.
The prediction fails. Use marginal assignment as the
cheaper uncertainty-aware variant. Test whether
recent observations or old regimes matter more than
scheduler complexity after hidden shifts.

## 178. Recent evidence versus deep retrieval after action-delay drift
Freeze seeds 17813–17844, 48 balanced probe issues and
stable, permanent novel change, or return after a novel
excursion. The final regime starts at 18–22 on novel and
34–38 on return. Events previously in flight retain their
issued delays. Compare posterior fitting to all 48,
last 24, or last 12 responses, plus a cold 12-response
prior with the same marginal assignment. Oracle-clean
tracks the start of the true final issue regime and
waits three extra response ticks; it is a diagnostic
using unavailable onset information. The number
of observed responses and test clocks are matched.
Predict archive-12 beats archive-48 by >=2 points on
permanent novel shift, and loses <=1.5 on stable.
Record return separately and contrast cold-12 to test
whether the archive prior contributes after a drift.

### Result 178
Frozen 5adbfbe. Novel archive-12 1,903/2,016 vs full
archive 1,895 (+.40 points; paired 95% world bootstrap
-.25 to +1.09, 10,000 reseeds from 17813) and cold-12
1,904. This missed the +2 prediction. Stable tied full.
On returns, archive-12 beat archive-24 1,915 to 1,885
(+1.49 points), and cold-12 1,915 to 1,902 (+.64).
Full archive still scored 1,920. The observed
deadline-success rates near 95% leave little visible
headroom. Isolate goal difficulty using paired earlier
deadlines and a known-regime scheduling diagnostic.

## 179. Test deadline slack as a masking variable
Freeze seeds 17909–17940. Repeat 178 on paired goal clocks
and tighten every deadline by one tick, preserving actions,
observations, goals, jitter and seeds. Add a known-lag
diagnostic with the same marginal scheduler and nominal
jitter. This cannot see realized jitter. Predict tighter
clocks enlarge the best learned-vs-known novel gap by
at least one point, and enlarge the short-vs-full novel
difference by at least one point. Tight clocks may
reduce feasibility as well as increase sensitivity.
Report all scenario/budget counts and seed-paired
differences, rather than treating 63 goals per seed as
independent. This consumes no additional observations.

### Result 179
Frozen afaad3b. One-tick tightening dropped best novel
learned successes from 1,906 to 1,366/2,016 and the
known-lag diagnostic from 1,910 to 1,370, so the best
learned gap stayed four goals (.20 points). Novel
short-minus-full rose from +6 to +25 successes, an
increase of .94 points, narrowly missing the one-point
prediction. The tight regime changed feasibility more
than it separated timing policies. Deadline-planning
differences in these simulators are workload-dependent;
keep simple marginal assignment and fixed recent
evidence as controls for future transfer tests.

The 175–180 continuation is defined in NATURAL_EXCEPTIONS.md.
Keep simpler marginal assignment, mean slack and fixed
recent histories as controls. Coupled delayed effects,
unknown action ownership and multistep intervention
remain unverified by these deadline studies.

## 185. Coupled delayed effects under multistep transfer
Freeze seeds 18501–18540. A known four-action topology,
known one/two-tick delays and known guard bit/secondary
toggle are supplied. For each action learn whether the
guard is read at issue or arrival. Effects due on the
same tick use the common pre-arrival state and compose
by XOR. Enumerate 16 clock assignments using
teacher-forced observed states and 26 passive issues.
Archived clock candidate learned from 90 issues,
persisted and reopened before evaluation. Compare
global-clock (both fixed clocks with fit selection),
archive-only, cold 16-way fit, and archive-aware fit
with .75 loss units per changed action. Evaluate
archived return, one changed clock and all clocks
inverted. BFS plans on state plus pending queue,
targeting queue-drained states with oracle shortest
path four or more moves, at most seven. Evaluate
exact actual queue-drained endpoint, no replanning.
Predict archive-aware fitting improves partial-shift
exact planning by >=3 points over cold without
losing >2 on inverted clocks. These known topology
simulators do not validate real planning.

### Result 185
Frozen 2484f39. Partial-shift success for archived edit was
844/894 vs cold 786/894 (+6.49 points). On inverted clocks
the same prior scored 705/901 vs cold 831/901 (-13.98).
Archived return reached 883/883 vs cold 798/883.
The joint prediction fails. An additive prior can select
an archived variant that contradicts clean observations.
Test archive tie-breaking only and universal plans over
the equally consistent models. Preserve the plan coverage
cost of requiring unanimity.

## 186. Tie-only transfer and invariant plans
Freeze 18601–18640 and the same clean 26-issue evaluation.
Fit all 16 clock choices. Add tie-only archive preference
within the set of minimum-error models, and product-state
BFS targeting an exact queue-drained state in every
minimum-error clock choice. If no such path within seven
actions and 16,000 product states exists, abstain.
Compare cold and additive archive edit with matched
goals, identical observation budget and model topology.
Predict tie-only recovers >=5 inverted-shift points over
additive edit, and loses <=2 exact points on partial shift.
Predict universal planner zero failed executed plans
under the clean known-model assumptions. Measure planning
coverage, mode ambiguity and search truncation separately.
Product search expands a larger state than simple one-model
planning; those abstentions are not counted as successes.

### Result 186
Frozen 6ec644a. Inverted exact success was 709/877 additive,
722/877 ties, 845/877 cold; the 1.48-point tie-only recovery
missed its target. Partial ties and additive each got 845/883.
Invariant product-state search returned a correct plan on
all 2,642 goals across three regimes, with no truncation.
At least two modes fit on 28 return, 28 partial and 29
inverted worlds. In every case, the true mode was included
by construction under clean sensing and known topology.
One plausible cause of perfect coverage is that waiting
between actions bypasses clock ambiguity. Compare that
simple clock-independent control under the same horizon,
and stress sensing errors before claiming robust execution.

## 187. Waiting control, noisy clock inference and model-set width
Freeze 18711–18738, same six-to-seven-move cap and
known topology, 26 clean or paired 10% single-bit-corrupted
training readings. Hold execution noise at zero. Compare
strictly draining the queue between every issued action,
tie-selected single model, invariant search over
minimum-error models, and invariant search within two
extra bit errors. Goals and actual execution are paired
across arms and observation settings. Predict invariant
clean solves at least 10 points more than serial waiting
at zero executed failures; on noisy trials widening
improves true-model coverage and cuts failures among
attempted plans by at least 25% relative to narrow
invariant planning. Report selected-model containment,
plan lengths/coverage and any truncation.

### Result 187
Frozen 1c1f40b. On 1,426 clean goals, invariant search
solved all 1,426 and waiting solved 1,146 (19.64-point
coverage gap), with no failed executions. Under paired
noisy observations, the narrow model set contained the
truth on 67/84 worlds, widened on 83/84. Narrow invariant
planning failed 57/1,426 executed plans; widening failed
zero on these seeds with the same coverage, and averaged
4.59 actions vs 4.29. Waiting remained safe but missed 280
goals within the horizon. Search truncated in nine noisy
starts across both invariant searches. Zero observed
failures is not a guarantee: one widened set still omitted
the truth, and imposed noise, guard topology and delays
are restricted. Compare robustness under contaminated
archived topology or shifted guard predicates next.

## 190. Hidden guard drift and burst sensor noise
Freeze 19011–19042. Reuse known action lags and effect
destinations, but the predicate bit guarding one conditional
toggle can change. Hide which of two guard bits is active
and fit both possibilities plus all 16 clocks using 24
issues. A single sensor bit is flipped for four consecutive
observations. Compare stable and coupled guard/clock drift.
Controls: hold archived guard, select best jointly inferred
guard, true-guard diagnostic, and wait-between-issues using
inferred guard. Search invariant product plans for minimum
error and two extra error sets, max 3,800 product states and
seven moves; record truncation and wrong executions. Predict
widening retains the true model more often and cuts failed
executions by at least 25%, with at least 85% of the best
single-model planning coverage. This deliberately contains
the guard alternative, excludes unknown primary destinations,
and uses no execution noise.

### Result 190
Frozen 5289ee1. Minimum-error sets retained the true
model in 57/64 worlds; widening retained 64/64. On 1,102
goals, narrow invariant planning executed all and failed
26. Widened executed 1,049 (95.2%) and failed zero.
Hidden-guard single-model planning solved 984, versus
848 for fixed archived guard and 1,025 for oracle guard
with fitted clock. Waiting solved 877 and still failed
36 due to incorrect inferred guard. There were 232
truncated product searches across both invariant
candidate sets and all starts. Better containment and
safety came at coverage and search costs within this
known-alternative fixture. Test whether active arrival-
aware probes reduce the ambiguity at equal issue budget.

## 191. Active probes for delayed guard identification
Freeze 19111–19134, 20 issued probes, same 32 known
guard/clock hypotheses and a fixed three-response burst
error. Compare random probes and repeatable balanced
round robin against using each possible action followed
by two hypothetical idle responses to score separation
of candidate response signatures. Weight candidates by
exp of negative cumulative mismatch (half bit units in
base two). Execute only the first issued action and
reconsider after each real response; hypothetical
rollouts consume compute only. Target plan queries,
sensor patterns and total issued probe count are shared
across policies. Filter the learned model set within
two bit errors of minimum and use the same bounded
invariant search. Predict active reduces average
candidate count by >=20% compared with both controls
while retaining truth in at least as many worlds and
without losing >=5 points of planned coverage. This
is a controlled system-identification procedure.

### Result 191
Frozen e412bbb. On 24 worlds, all methods retained the
true model. Candidate-set sizes averaged 6.125 random,
7.417 round robin, and 1.500 active. Active planned and
solved 189/189 goals, versus random 186/189 and round
robin 188/189. Active truncated two bounded searches
versus 30 random and 24 round-robin. The prediction
passes on candidate-set size and coverage. Information-
directed probes use more online CPU than fixed probes.
Verify against a timing-aware waiting schedule with a
larger, unseen latent family before adopting.

## 192. Active probes with 128 structural alternatives
Freeze 19207–19230, two unknown guard bits, one unknown
primary delay, and all 16 clock patterns. Test two three-
response sensor bursts. Use identical 24-issue budgets,
same known world family, and paired goals. Compare the
active response-signature rule with random and isolated
fixed probes, which issue one action and wait twice.
Use the same fitting error allowance and product-search
bound. Predict active reduces the mean retained set by
>=20% over both controls without dropping more than one
additional true model or >5 coverage points. If narrow
sets harm containment, prospectively calibrate residual
slack on a separate development family rather than
retuning this held-out challenge.

### Result 192
Frozen 544a390. On 24 unseen worlds with 128 structural
alternatives, all policies retained the true model.
Active probing kept 90 candidate fits in aggregate
(3.75/world) versus 158 for random and 864 for isolated
(6.58 and 36/world), reductions of 43.0% and 89.6%.
Active solved 184/185 goals, random 179, isolated 157,
without any failed executions under the correct model
family. Truncated start counts were two, 28 and 46.
This generalizes the ambiguity reduction to the larger
fixture. Fixed isolation had little power to identify
guard timing because it deliberately prevents concurrent
effects. Distinguish probe informativeness from safe
goal execution. Window length, latent family and explicit
simulation remain controlled.

Experiments 188–194 and the newest replay verifier are
recorded in DIALOGUE_REPLAY.md. The active-control result
motivates causal probe efficiency, not autonomous action
in an open environment. Future replications should score
information gain, CPU cost and incomplete observed-model
families with separately frozen controls.

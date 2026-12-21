# Experiment 98 · Equal false-write limit under evidence drift

Parent d2b6847. CPU-only paired simulation. One candidate per trial.
Same latent truth, prior and observation for all policies. A commit
cutoff is selected on three calibration draws at reliability
(sensitivity, false-positive rate) of (.95,.05), (.80,.15), (.65,.30).
Require at most 1% false writes among false candidates at every
calibration point. Choose lowest mean calibration cost. Four fresh
test regimes and seeds evaluate generalization, including one beyond
the training envelope. Draw 24,000 trials per regime. Priors and
grid are fixed in robust98.py. Keep experiment 97's costs.

Compare a no-read control, always read, nominal one-step read and
a conservative one-step read. The last method commits only when
every listed scenario clears the posterior cutoff and reads only
when the maximum expected loss over listed scenarios favors
reading. This is a finite scenario policy, not a continuous
guarantee. No labels available at decision time. Predict the
conservative method stays near the false-write cap and outperforms
no-read on at least one in-envelope regime under the same cap.

7911225. Robust reduced held-out per-case loss from .798/.796/.788
to .760/.776/.782 in three in-envelope regimes and increased recall
from 14.9–15.8% to 26.0–28.6%. Outside the envelope, cost rose from
.789 to .794. Nominal read matched the cap and was cheaper than robust
only in the strongest regime. All methods passed the common 1% limit.
Robust still exceeded the actual no-read false-positive rate in every
test. Passing a common cap therefore does not pass the project's
no-increase gate. Retain that distinction.

# Experiment 99 · Match the no-read policy's observed harm

Allow different commit cutoffs for direct and post-read actions.
Compare against the frozen .955 no-read baseline. Candidate parameters
are scored only on fresh calibration streams with a conservative
out-of-envelope case included. Require wrong count no greater than
no-read in each calibration regime. Use mean cost to select among
feasible policies. Reuse the broad synthetic generator but fresh seeds
and intermediate reliability values. Report matched-pair wrong-write
deltas with seed clustering. Predict that a two-cutoff policy can
improve recall by five percentage points at the same or lower harm
on average and reduce cost in the first two test regimes.

1c145fd. Two-cutoff optimization selected the exact no-read policy
(.955 direct, .90 unused post-read cutoff). All 32 test seeds tied
on recall, wrong writes, cost and reads. Prediction rejected.
A restricted policy family can hide a gain. Compute the best
finite policy frontier for this simulator before adding thresholds.

# Experiment 100 · Compute the constrained policy frontier

Enumerate all deterministic one-read decision trees, including
no-read terminal actions, for each prior. Linear programming can
mix these trees per prior. Require equal or lower expected wrong
writes than the no-read policy at every training reliability point.
Minimize mean expected cost. Compare robust, nominal-only and a
matched-regime oracle. Report exact held-out expectations separately
from Monte Carlo. Test a debit-free read as a diagnostic separating
read cost from the information limit. Predict the oracle benefits
in the strongest regime and the robust policy yields little gain.

a723da2. Robust frontier tied no-read at cost .79917 and recall
15.22% in every held-out case. Per-regime oracle reduced cost to
.72884 and .79394 with recall 40.74% and 25.81% in the two stronger
conditions, at exactly the baseline expected false-write rate.
The two weaker oracles read nothing. Nominal fit violated equal harm
on all held-out regimes. A policy optimized with free reads lost its
advantage on weak regimes when measured at the actual .4 read cost.
This is an exact finite-model bound, conditional on the priors,
one-read action space and loss values.

# Experiment 101 · Calibrate the evidence source before reading

Condition the policy on source, using audit labels collected before
test. Estimate exact binomial intervals using 1,200 true and 1,200
false examples per source. Use a 95% joint confidence rectangle via
Bonferroni over sensitivity and false-positive rate. Per-source
policy constraints cover all four corners. For one read, expected
state/action frequencies are affine in those two rates.
Compare pooled intervals, per-source intervals and true-rate oracle.
Hold out paired cases with fresh seeds. Also test two sources whose
calibration became stale. Predict stable strong sources improve
cost and recall at baseline expected harm, and a large unmonitored
shift can violate that harm target.

c3109b0. Stable calibrated source 0 gained 37.18 recall points,
reduced cost .79917 to .68371 and stayed below baseline FPR
(.2766% vs .3597%). Source 1 gained 11.27 points with lower cost
and harm. Weak sources selected no reads. On stale source 0,
FPR reached 1.3829% and cost .92010. Source 1 also exceeded
baseline harm. Prediction held. Labels here are deliberately
balanced audits of each class, cheap only in the simulator.

# Experiment 102 · Delayed calibration under drift

Controlled 16-period schedules, zero conflict between data and
training. Good source starts with 1,200 audit labels per class at
period zero. Draw new audited labels for each period with a
two-period delivery delay and 200 per class per period. Compare
static, rolling last-three audited periods and uncertainty widened
by .025 per metric per period since the earliest included audit.
Use both an abrupt shift and a slow reduction with recovery. Exact
per-period cost and harm given the calculated policy, averaged over
four fresh draws of the audit counts for each shift. Predict the
widened policy reduces harm on gradual shift, while neither
adaptive policy avoids an abrupt violation before feedback arrives.
No future labels reach a policy. Label costs reported separately.

92223df. First output failed to serialize NumPy's integer violation
count. Converted each predicate to a Python bool and reran before
reading results. On gradual shift padded auditing had 0/64 violations
with recall 24.17% vs 15.22% and cost .77849 vs .79917. On abrupt
shift it had 11/64 period violations despite lower mean FPR and cost.
Peak FPR .686% versus baseline .360%. Rolling peaked at 1.697%.
Four paths per schedule are clustered around the same imposed shifts.
The simulation used 2,400 initial labels plus 6,400 later labels per
path. Scored costs exclude audit labels.

# Experiment 103 · Unlabelled sentinel before promotion

Take 400 unlabelled evidence reads in each of two prior-score strata
at the start of each period, p=.08 and .95. Compare positive signal
counts against the initial calibration rectangle using a two-sided
99% predictive interval (union of binomial tails). If either stratum
escapes, use baseline for the period. Repeat across the delayed
audits of 102 and two fresh sentinel RNG seeds. Include sentinel reads
in the cost at 800 reads per 24,000 action opportunities. Predict
that large abrupt shifts will trigger before any batch writes.
Test a stable source and a source whose errors shift only in the
middle bins. This exposes the stratified sentinel's blind spot.

51a474a. Fixed JSON serialization for the NumPy-valued count before
scoring. Sentinel flagged all 48 abrupt degraded periods, yielding
zero of 128 harm violations and cost .77746 including read overhead.
Gradual shift had 84 alarms and cost .79419, close to the .79917
baseline. Stable had zero alarms. Hidden shift hit 1.6386% FPR
with zero alarms. The method has no general safety guarantee.

# Experiment 104 · Identical observable evidence under hidden drift

Construct two generators with the exact same joint distribution of
prior score and retrieved binary signal. Within each score stratum,
increase the false-positive rate and compensate by lowering
sensitivity. Freeze monitor strata using the calibrated policy's
exposure to false writes. Evaluate a labelled pre-write spot audit
at 100 true and 100 false examples per selected stratum. Compare
unlabelled and labelled checks on paired sampled signals and compute
expected harm. Predict identical unlabelled decisions in both worlds
and labelled checks detect most degraded batches. Account for the
spot-audit read cost and estimate the per-label break-even cost.

fb349ee. The unlabelled monitor made the same eight alarms in
both worlds, as required by the common observable distribution.
Unaudited FPR rose from .2726% to 1.9084%. Labelled checks detected
256/256 hidden batches, with 13/256 false alarms on the stable
world. Auditing kept hidden harm at the .3597% baseline but cost
.80583 after reads vs .79917 for baseline. Stable audited cost
.69691 before any monetary or labour cost of labels. The apparent
stable break-even label cost is 6.14 synthetic loss units, under a
24,000-case batching assumption. Truth labels, prior calibration,
and the direction of the shift are simulator inputs. There is
no general guarantee that the selected two strata catch other shifts.

## Decision

Keep the experimental controller offline. The exact robust frontier
tied no-read when source reliability was unknown. Labelled stable
sources showed simulated gains. A hidden source shift can defeat
any detector confined to the unchanged observables. Delayed labels
and the cost of holding a decision must be evaluated jointly.
This series does not pass the independent conversational, transfer,
or RAM and end-to-end storage gates in MULTISTEP.md.

Run python verify_robust_decision.py and python -m unittest discover -q
with requirements.txt. All runs used CPU. No private input data,
model weights, or original benchmark corpus are included.

NEXT 105. Connect simulated evidence decisions to the durable
pending-clarification journal. Test a frozen batch with actual
SQLite append, resolve, historical query, recovery, and audit costs.
Use a risk–coverage table with matched false writes and separate
measurements for authenticated explicit clarification and inferred
evidence. Hold out actor/target families and delayed approvals.
Compare direct no-read, exact structured clarification and temporal
BM25 with the same evidence budget. Preserve original LoCoMo scores.
Continue the real-language and dense baseline gates before any
end-to-end claims. Use a fresh process for RAM and on-disk byte sizes.

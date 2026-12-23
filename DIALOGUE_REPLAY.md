# Bitemporal dialogues and claim binding

## 181. Fresh contradiction families and explicit role features
Freeze seed 18137, 400 test examples per label, excluding
all 180 IDs. Match training rows across methods, removing
any development example with a normalized sentence in the
test sample. Compare the previous lexical pair classifier
with the same classifier plus a small transparent surface
slot parser, signed preference, subject, relation and
value compatibility. The metadata arm shares the model
and text budget but receives dataset triples as an oracle
diagnostic only. Report complete pair parser coverage and
results by natural relation and contradiction generator.
Predict at least 20% fewer contradictory pairs wrongly
affirmed than lexical alone with at most two points lost
in test exact accuracy. High accuracy using the metadata
arm may reflect the dataset construction procedure,
not generalizable text understanding.

### Result 181
Frozen fd2144b. Both arms fit 15,945 shared development rows
and scored 1,200 new test IDs. Both utterances matched a parser
pattern on 137 cases. Surface slot and structural features jointly
raised exact accuracy from 717/1,200 to 764/1,200 and cut false
support on explicit contradictions from 99 to 71 (-28.3%).
There were 208 missed contradictions, down from 241. Of the 28
reduced false affirmations, 23 came from numerical edits
(47 to 24), and one relation-swap subgroup worsened (8 to 11).
Annotated triple features reached 1,155 exact with zero false
support. The fitted oracle sees dataset-provided structure and
is not an automatic role-binding result. Isolate the effects of
the numeric flags before attributing the language gain to slots.

## 182. Attribution of the gain on unseen utterances
Use all official test pairs whose two normalized texts
are disjoint from both earlier cohorts. Refit all readers
to the same utterance-filtered development set. Compare
the lexical baseline, just the numeric flags, role and
scope features with numeric flags removed, and the full
181 feature set. This stronger exclusion leaves an
imbalanced cohort and changes the natural subtype mixture.
Report macro F1 and contradictions by subtype. Predict
that the numeric-only arm accounts for at least 70% of
the full reduction in false affirmations, where the full
model actually reduces them. Treat subtype transfer
outside this cohort separately.

### Result 182
Frozen 090398b. Utterance-disjoint test: 1,179 pairs, 697
neutral, 291 entailments and 191 contradictions; 16,487
filtered development rows. Of the 191 contradictions,
175 are numeric edits. Lexical macro F1 .5977, numeric
.6994, role-only .5903, full .6962. False support counts
115, 65, 120 and 68. Numeric alone recovered all of
the full reduction; role-only slightly worsened the
original errors. The disjoint cohort tests mostly
numeric contradiction transfer and does not validate
general semantic slot binding. Preserve the numeric-only
reader as a simpler predictive control.

## 183. Natural premises, synthetic event chronology
Freeze seed 18331 and 64 hash-picked anchors with
official positive, negative and neutral premise rows.
Exclude all previous scored pair IDs and train on
development data after excluding any sampled utterance.
Surviving anchors can overlap earlier cohorts; the
premise pairs are new and this is not an independent
dialogue-session holdout. Retain the trained numeric pair
reader. Put each premise on synthetic effective and
ingestion clocks, with same-timestamp conflicts,
revocations of applicability by cutoff, other speaker
and no eligible evidence. The fixture does not establish
real-life revisions between incompatible utterances.
All three retrieval controls enforce the same role and
both temporal cutoffs, use four windows of at most
80 words and run an identical latest valid event
classifier. Compare pure recency, temporal BM25 with
.12 recency adjustment, and pinned CPU MiniLM.
Measure classifier error with all visible sources and
retrieval with an annotated stance oracle separately.
Predict at least one of cut retrieval or stance costs
10 points or more versus a perfect oracle. No
promotion or automatic write action.

### Result 183
Frozen 323d3af. 384 queries from 64 anchors; exact update
counts: recency 150, temporal BM25 175, dense 178, all-visible
reader 166. With annotated stance substituted, retrieval-only
accuracy was 319, 339, 359 and 384 respectively. Dense
missed 60 of 64 conflicts and asserted on 33 of 64 unknown
cases. All-visible input missed 58 conflicts and asserted on
40 unknown cases. Stance dominates the error. More context
can surface irrelevant evidence. Repeat on different anchors
with separately calibrated relevance and stance.

## 184. Calibrated relevance and stance on fresh anchors
Freeze 18431, 64 anchors disjoint from 183 and previous
pairwise IDs. Use identical chronology, source budgets
and retrievers. Train a query-hash split of utterance-
filtered development examples, purging calibration
utterances from fit. Compare raw, calibrated joint and
relevance times polarity. Select thresholds on pair
calibration only; prefer <=15% neutral assertions then
correct determinate claims minus twice wrong ones.
Predict staged dense reduces false affirmations and
unknown assertions by >=25% vs raw and retains >=75%
of determinate correct answers. Unknown means lack of
eligible decisive evidence. No write authority follows.

### Result 184
Frozen 852b7ac. 6,073 fit pairs and 2,861 calibration pairs;
both cutoffs .65. The disjoint 64-anchor dense raw,
calibrated joint, and staged arms got 186, 155 and
164 of 384. Correct determinate counts were 158, 107
and 119. Unknown assertions were 36, 16 and 19;
false support 71, 65 and 65; recovered explicit
conflicts 14, four and seven. The staged arm
retained 75.3% of correct determinate cases, reduced
unknown assertions 47%, and reduced false support
only 8.5%, missing the joint prediction. Calibration
on individual natural pairs does not account for
the accumulation and masking of incorrect statements
when resolving a timeline. Follow up with development
replay-level calibration and separate dual-witness
rules for conflict. The integrated natural archive
remains unsuitable for automatic memory promotion.

## Replay and next experiment
Run the regression suite and python verify_replay187.py
DNLI_DEV DNLI_TEST DENSE_DIR. It validates pinned assets
and replays 181–187 in series. Use --sample-last to
recompute the first and last 187 seeds while fully
reproducing all other experiments. The recorded 187
scores include all seeds and plan checks. The 185–187
protocols and results are in DELAY_TRANSFER.md.

NEXT 188. Calibrate on development-only synthetic
chronologies rather than independent pairs. Compare
appropriate retrieval controls and use a double-claim
promotion rule: do not infer conflict or an update from
a single uncertain premise classification; require
provenance for both sides under the same ingestion and
effective-time snapshot. Hold out anchor groups not
used by 183–184, and retain equal four-source budgets.
Report false support, missed conflicts and determinate
coverage together at prespecified operating points.
For delayed planning, test hidden guard/ownership
structure and correlated noise with the waiting and
invariant controls, measuring failure after the true
model leaves the fitted set. Preserve the independent
data requirements and original research gates.

## 188. Replay-level calibration and deduplicated corroboration
Freeze 18837, all eligible fresh test anchors with at least
two distinct positive, negative and neutral premises, and
36 development anchors excluded from lexical training.
Exclude prior scored pair IDs and replay anchors. Attach
synthetic effective and ingestion times and roles as in
183, including single and double updates, two equal-tick
conflict families and late/inapplicable claims. Compare
same four-window temporal BM25, recency and MiniLM
controls. All share the numeric reader. Fit thresholds
on development replay outcomes, prioritizing <=20%
assertions on unknown states, then correct determinate
minus twice wrong determinate. Compare a single
high-confidence event with optional corroboration of
two distinct utterances of the same predicted stance
at the same tick. Conflict requires a witness on each
side. Predict at least 20% fewer dense false support
outputs at >=90% of its determinate accuracy.
The distinct utterances are correlated synthetic
witnesses to a hypothesis, not independent authorities.

### Result 188
Frozen d67f8b4. 34 fresh test anchors (204 probes),
36 development anchors (216 probes), 8,956 fit pairs.
Single-claim calibration chose 1.01 for every retrieval
arm and emitted nothing. Corroboration chose 1.01/.65
and made 20 correct determinate and 30 false support
outputs on dense, with no accepted conflict. BM25
corroboration gave 20 correct and 29 false support.
The comparison cannot establish relative safety or
coverage against an all-abstaining control. Among the
dense recovered determinate answers and errors, the
rule frequently affirmed the previous prevailing
state while later contradiction candidates went
unaccepted. Test a veto for stale readout using fixed
nondegenerate thresholds. Label repeated anchor and
text reuse as an error-isolation study.

## 189. Stale-claim veto as a paired error-isolation test
Use the same 34 test anchors, fixed thresholds .65 high
and .55 corroboration, no runtime threshold tuning.
Compare single-high, corroboration, and corroboration
that defers a determinate claim when a selected source
at/after its effective time assigns >=.32 to the
opposing stance. Keep the same four-window budget and
deduplicate witness text. Model remains lexical-numeric,
refit with exact test utterance exclusion. Predict veto
cuts dense false support by >=25% while retaining >=75%
of correct determinate decisions. This diagnostic reuses
test content and cannot prove generalization. Report
coverage tradeoff and isolate failures on single-update,
double-update and conflict families.

### Result 189
Frozen c05366a. On the reused 204-probe diagnostic, dense
single/corroborated/veto correct determinate counts
were 31/32/22. False support counts were 110/111/57.
The veto halved false support but retained only 68.75%
of corroborated correct determinate answers, below
the 75% target. Dense variants recovered no exact
conflicts; each issued one unknown claim incorrectly.
BM25 corroboration produced 34 correct and one true
conflict, dropping to 24 correct under the veto.
These fixed aggressive thresholds defeat the
all-abstaining comparison but have unacceptable
false support. In particular, confidence does not
repair polarity discrimination. Further causal
testing should vary evidence noise and compare source
structure before tuning thresholds on any reused sample.

## 193. Deferred typed confirmation and read-time quarantine
Freeze seeds 19313, 19331 and 19351 and 30 subjects each.
Session log stores typed polarity proposals and actual
attestations as separate durable records. Acceptance
requires two distinct identified origin groups, not two
messages. Reject events withdraw that proposal. A newer
unresolved assertion can block answering rather than
silently return the old value; a certified same-time
clash yields conflict. Reopen then probe known and
effective cutoffs. Compare eager latest after current
rejections, single-origin, two-origin with fallthrough,
and two-origin with explicit pending state. Fixtures
provide independently specified expected results before
and after delayed approvals, duplicate provenance,
rejection, late old reports and source clashes. Predict
pending state matches every expected decision and
prevents false old approvals. Origin correlation is
an input assumption and the trained reader does not
have authority to generate confirmations.

### Result 193
Frozen 3660afb. Pending quarantine matched 600/600 explicit
expectations after reopening. Eager and single-origin each
matched 300, issued 270 wrong determinate answers and 30
false conflicts. Two-origin fallthrough also matched 300
and issued 300 stale determinate answers. This tests
authored attestation and pending semantics under trusted
origin IDs, not inference accuracy. It assumes votes do
not reorganize inside one origin. Next distinguish a
withdrawn vote from a new opposing assertion and make
out-of-order authenticated records reopen correctly.

## 194. Per-origin authority revision on historical snapshots
Freeze seeds 19409, 19433, 19459 and 40 subjects per
seed. Add a withdrawal event distinct from claim rejection.
Resolve each origin at its latest effective tick within
both cutoffs. Two contrary vote types at the same time
make that origin abstain. Newer withdrawal of a rejection
releases the hold from that origin. Compare the 193
all-ever votes reducer under exactly the same rows to
latest-per-origin resolution. Reopen before scoring.
Predict zero wrong determinate decisions and exact
agreement with fixture across all phases; the legacy
reducer should affirm a withdrawn claim or wrongly
retain a rejected state. Full adjudication policy here is
typed and experimental. A production origin must
be authenticated and provenance roots are not inferred
from language.

### Result 194
Frozen fd5f798. Latest per-origin reducer matched all
1,020 expected reads across historical knowledge and
effective cutoffs. All-ever origin control matched 600
and issued 420 unsafe determinate outputs. Reusing
the previous origin state after withdrawal, late old
confirmation, or lifting a rejection changes the answer
even when event storage and known/effective visibility
are identical. This establishes the defined typed
origin policy on reopened fixtures, not the reliability
of an inferred author identity.

## Reproduction and next experiment
Run python -m unittest discover -q and
python verify_admission194.py DNLI_DEV DNLI_TEST DENSE_DIR.
The verifier replays 188–194 serially, checks pinned
inputs and compares deterministic outputs. Raw
corpora and modelweights remain absent from Git.

NEXT 195. Test conflicting origin votes and attestations that
arrive during a read transaction. Compare batched per-origin
history, a query-safe scoped index and pinned prior snapshots
on long event histories, with retractions, repairs and
correlated-source duplicates. Verify evidence IDs and status
before comparing latency. Treat learned natural-language
claims as proposals only until separately verified
authority can be established. Design a new independently
annotated conversation test with held-out source and
session boundaries before asserting end-to-end gains.
For delayed effects, ablate active-probe compute and
partial observability, and compare constrained probe
selection under an unseen family. Preserve the original
gates and sealed LoCoMo final slice.

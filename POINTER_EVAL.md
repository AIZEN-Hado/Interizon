# 133. Ranked pointers under a shared four-record budget

Parent da55410. Freeze generator, temporal visibility and budget before
scoring. Each query supplies actor, operands, operation and as-of date
to both temporal BM25 and local quantized MiniLM. Two pointers per
operand, using two extra for single-slot questions, with at most
four unique records total. No model-generated JSON. Compare shortlist
evidence availability, top-choice evidence and executable coverage
using the exact 130 verifier on the shortlist alone. Full-window
execution is a diagnostic only. No model tuning. Seeds 13311, 13327,
13361 and 13381. Each has 60 questions balanced over direct, actor
collision, late revision, conflict and nonasserted scope.
Prediction. At least one ranker recovers >=80% of eligible sources,
but bounded retrieval will omit conflicting evidence and can make
unsupported assertions. This exact-grammar synthetic test isolates
pointer selection. Real-language follow-up remains necessary.

Discarded the initial attempt before analysis. Date fixtures used
identical text for older and latest completions, so gold IDs must match
both date and text. Added an exact-verifier assertion for every case.

### Result 133
Corrected code 484f255, 240 cases. Both rankers found all required IDs
on 144/144 supported cases. Temporal BM25 placed the exact pointers
first for 144/144, compared with 42/144 for MiniLM. Bounded MiniLM
asserted nine unresolved conflicts; looking at all eligible rows
removed all nine. BM25 reached 240/240 and MiniLM reached 231/240
under bounded verification. All answered cases were correct; the
failure was unsupported assertion. The lexical control saturates this
canonical fixture, so it cannot establish a novel retrieval gain.

## 134. Conflicts hidden by repeated reports
Freeze three new seeds 13409, 13433, 13457. Generate the same five
layouts with fresh identities, plus a burst of five copies on the
latest day for every matching first-operand assertion except an
opposing value. Every method sees the same visible history and has
four unique returned record slots. Controls are as-of BM25, MiniLM,
and exact latest-per-key lookup with deterministic ties (typed, no
conflict flag). Compare to a write-time latest-state index that
stores one representative plus a monotone disagreement flag per
key/date. Predict zero unsupported or wrong definite answers for
the write-time index and at least one unsupported answer for each
shortlist-only control. Require unchanged exact answer coverage.
The index has access to all visible parsed rows during ingestion.
This test holds output bandwidth fixed, not indexing cost.

### Result 134
Frozen code c7347b3. Across 180 cases, each method correctly answered
all 108 supported cases. Unsupported counts among 72 unanswerables
were 7 for BM25, 7 for MiniLM, 24 for exact latest and 0 for the
disagreement index. All were concentrated in conflict layouts, with
zero wrong definite answers on labelled supported cases. Constant
state per active key is enough for a fixed cutoff and exact event
grammar. Historical as-of or out-of-order ingestion needs versioned
per-key state or replay; this run demonstrates neither indexed
persistence nor correct parsing of real messages.

## 135. Independent annotated turn selection
Select the first 12 answerable knowledge-update and 12 multi-session
questions after hash index 183, removing all case IDs previously
scored in 120–129 and 131. No case text, gold labels or weights enter
the repo. Use first-session-window temporal BM25, dense and RRF as
controls. Test two lexical contenders per session with dense-temporal
RRF; distinct sessions and at most four 80-word windows are still
required. Hold the temporal weighting and RRF coefficients fixed from
123. Predict two contenders gain at least two complete marked-source
cases over one-contender RRF without losing complete session hits.
Track both session and marked-turn success. A marked turn is an
annotation proxy; a window in that turn may miss the specific span.
The ranking may examine twice as many windows, so report its candidate
count and time. This is an evidence test, not official answer scoring.

### Result 135
Frozen code 4fb4813. The corpus partition excludes scored IDs from
prior work, with 12 examples in each of two categories and no
training. One-window temporal BM25, frozen MiniLM and RRF had
complete session coverage of 16, 17 and 19 of 24; complete marked
coverage was 7, 6 and 7. With two windows per session, RRF still had
19 complete sessions, but only four complete marked cases. One
paired case improved and four regressed, all in knowledge-update.
Multisession complete marked coverage stayed 1/12. Of 24 cases,
22 have a marked turn in every labelled session visible at cutoff.
So an all-visible-turn oracle cannot reach 24/24 on this metric.
The intervention fails its gain prediction and doubles the number
encoded (1,116 to 2,232). The shared two-window dense pass averaged
about 2.76 seconds per case on one CPU thread. The sampled turn
annotations establish an evidence bottleneck, with no claim about
reasoning accuracy. Keep one-window RRF as a strong baseline and
test answer-turn selection within fixed sessions next.

## 136. Persisting the disagreement index with historical queries
Carry the exact state invariant from 134 into SQLite. Keep the append
history and add a projection (key, valid timestamp, representative,
value, same-timestamp disagreement). A historical query walks the
key/date index backwards once. Compare an equally durable raw log
with a covering SQLite index and aggregate over the latest date.
Freeze seeds 13613, 13637, 13679, three mixed and three duplicate-heavy
workloads of 10,000 writes each, 1,800 queries each, database reopened
after each 1,000-write batch, shuffled arrivals and historical cutoffs.
Both must exactly match an in-memory full scan. Predict at least 2x
end-to-end p95 read speed on the duplicate workload, with total
projection+raw database size under 1.25x the control there. Measure
write overhead and test the same target on mixed workloads as a
secondary comparison. This exact-key synthetic test does not support
an independent natural-language quality claim or simultaneous writers.

### Result 136
Frozen code 47d7f64. Both databases matched the history-scan oracle
on 10,800 queries, including 1,598 conflicting states, after reopen
and with shuffled append order. Duplicate workloads passed the
predeclared targets on all three seeds (2.72–3.06x p95 read speedup
and 1.012–1.013x total disk). Mixed workloads used 1.358–1.363x disk,
with p95 speedups of 1.34–2.12x. Write costs rose 1.15–2.46x across
all workloads. This is a workload-dependent historical-index option.
It supports exact conflict detection but has no memory-quality
advantage over the conflict-aware indexed raw control. Timings are
sequential, local SQLite wall-clock estimates, including SQL call and
row fetch. File size includes full raw events and indexes. The
experiment does not measure application RAM, WAL concurrency, or
independent real-data conflict frequencies.

## Replay and next decision

Run the existing regression suite with python -m unittest discover -q.
Install requirements.txt plus onnxruntime==1.23.2 and
tokenizers==0.22.1 on a CPU-only host. Obtain the corpus and MiniLM
using asset120.json. Run python verify_pointers.py CORPUS DENSE_DIR.
It checks asset hashes and replays 133–136 sequentially. It excludes
wall-clock timings from equality. The bundle contains the complete
Git history, with no model files or independent corpus.

NEXT 137. Determine whether answer-turn selection improves after
fixing the session shortlist. Freeze a fresh disjoint LongMemEval
sample excluding IDs in 120–129, 131 and 135, balanced for
knowledge-update and multi-session. Compare temporal BM25 and
dense window selection within the exact same four one-window RRF
sessions, against lexical best-in-session, an adjacent-window pool
and a gold-session diagnostic. Freeze a 320-word cap and no labels
in ranking, test marked-turn coverage conditionally on the gold
session being in the shortlist, and grade quoted evidence in a
separate blind adjudication step. Keep the sealed LoCoMo holdout.
Do not gate natural-language autonomous write promotion on the
SQLite synthetic result. Research gates in FULL_TEST.md and
MULTISTEP.md remain open where prior evidence was insufficient.

## 137. Within-session reranking
Freeze 12 fresh update and 12 fresh multisession cases under the
branch120 hash order, excluding the 135 IDs and all earlier scored
IDs. Keep the one-window RRF session shortlist fixed and select one
window per session (four total, at most 320 content words). Compare
the unchanged lexical passage, all-window MiniLM, local RRF, and
RRF restricted to the lexical winner's turn and adjacent turns.
Measure full marked-turn coverage, plus the all-window annotation
ceiling overall and conditional on the fixed shortlist. Predict that
local RRF adds at least two complete marked cases without reducing
the number with any marked support. A win concerns this annotation
proxy; a blinded answer/quote check is still a follow-up.

### Result 137
Frozen code 22d6d25. On 24 new independent cases, fixed session
coverage was 19/24. Every marked source is visible for 22 cases
before session selection and 18 after fixing the shortlist. Full
marked-source coverage was 8 lexical, 0 dense, 6 local RRF and 5
adjacent RRF, with any marked support at 19, 14, 17 and 19. Local
fusion gained one complete case and lost three, all within update;
multisession complete marked-turn coverage stayed 1/12 with lexical
or either RRF selector. The prediction fails. Full-window reranking
cost about 5.83 seconds per question after initial session ranking,
scoring 4,102 windows across the sample. Preserve lexical passage
selection until an evidence-aware alternative proves a gain. Dense
similarity on these full conversation turns degrades passage choice.
The 18/24 ceiling inside the fixed shortlist leaves headroom for
better local selection. Marker presence remains a proxy for
sufficiency and these are not official answer grades.

Replay 133–136 was exact on deterministic fields. Verify 137 with
python verify_pointers.py CORPUS DENSE_DIR --sample137 for a two-case
replay and partition verification. Omit the flag for full serial
replay of all five experiments.

NEXT 138. Freeze another disjoint independent sample, excluding 137
as well. Use a label-blind first pass that extracts question anchors
(specific people, items and time qualifiers) and scores coverage of
distinct anchors within the lexical shortlist. Prefer original user
claims for knowledge updates through an explicit role prior, report
an ablation with the role prior removed, and compare lexical and
dense controls within the same sessions and output budget. Evaluate
marked-turn metrics and a separately blinded answer sufficiency
audit with exact quoted spans. Use the fixed-session ceiling as a
diagnostic. No deployment or automatic memory promotion. Preserve
the sealed LoCoMo final slice. Delay/drift and independent multistep
transfer gates still require their own evidence and should not be
inferred from this result.

## 138. Question anchors and user-turn prior
Freeze 12 further knowledge-update and 12 multisession cases in the
same hash order. Exclude 120–129, 131, 135 and 137 scored IDs.
Hold the four one-window RRF sessions and 320 content-word cap
fixed. Within each session compare lexical BM25, full-window
MiniLM, BM25 plus a user-role prior, BM25 plus query anchor coverage,
and BM25 plus both. IDF selects up to six distinct non-stop query
tokens observed in the visible corpus, with conservative plural
normalization, including named and numeric time tokens where
present. Use .25 for weighted fractional anchor coverage and .15
for the knowledge-update user-turn prior on BM25 normalized by each
session maximum. No calibration on evaluation cases. Predict the
combined variant gains at least two complete marked-source cases
over BM25 and no fewer cases with any marked support. For a separate
sufficiency check, compare lexical and combined passages on the
first four disagreements in hash order with method labels masked.
Require exact supporting quotation(s) and validate source offsets.
A single-reader audit is exploratory and is not official scoring.

### Result 138
Frozen code bb70280. Fixed session coverage was 22/24, and all
annotated turns were observable on 21 of these shortlists, compared
with 22 before session selection. Complete marked-source counts
were BM25 5, MiniLM 3, role 5, anchors 5 and anchors+role 5.
Combined ranking had markers in 17 cases versus 16 for BM25.
There were no paired changes in complete coverage and five cases
changed passage identity. The role ablation is task-type aware
and only boosts user turns on supplied knowledge-update questions.
The candidate sets had 3,839 windows. Anchor, role and lexical
scoring together took .20 seconds per question after shortlist
generation, compared with 5.93 seconds for the full dense pass.

A single reader scored the first four passage disagreements with
method identities and gold answers hidden. Exact quote spans were
validated against the source windows and stored as offsets and
hashes. At least one sufficient answer was recoverable in one
lexical packet and two combined packets. The two shared sufficient
sides each recovered order and delivery dates for a difference.
Another combined-only packet supplied a specific loyalty reward at
a stated point cost. That judgment establishes a concrete example
of a redeemable reward; the wording may admit more than one reward.
The other two comparisons lacked the ingredients or prices needed
for a complete total. This small, selected audit is diagnostic.

## 139. Adjacent-turn ranking and a shared answer reader
Audit 138 showed correctly retrieved topics with operands missing.
Freeze ten new update, ten multisession and eight unknown cases,
excluding the older scored IDs and 135, 137 and 138. To identify
short adjacent turns that depend on neighboring context, add .35
times the highest BM25 score in the preceding or following turn
to each candidate's own BM25. Select one original window per
session, with no neighbor text included in the actual reader
context. Compare the fixed one-window RRF/BM25 reference, temporal
BM25 session selection and dense session selection on the same
lexical representatives. The room-for-improvement diagnostic uses
a marked window in each visible gold session under the same cap.
Use the frozen 121 CPU extractive reader and abstention threshold,
all contexts at most four 80-word windows. Predict at least two
more complete marked cases and >=.03 higher mean answer token F1
on answerables than the fixed reference, without more unknown
queries receiving an answer. Record the annotated and exact
answer-string ceilings to spot aggregation or extraction failures.
The extractive reader has no learned arithmetic or aggregation.

139 correction, before any scored output. The predeclared exclusion
leaves only three fresh answerable update cases. The initial command
aborted with an empty output file on the partition cardinality check.
Use all three remaining update cases, ten multisession and eight
unknown. Validate the complete split before model inference. Keep
the original directional prediction on the resulting 13 answerable
cases, acknowledging low power and no independent update claim.

### Result 139
Frozen corrected code 455b35a. 13 answerable, eight unknown.
Neighbor propagation and fixed lexical selection had two complete
marked-source cases each. Answerable F1 rose .0385 to .0769 from
a single partly matching response, with no exact gains. Temporal
BM25 also reached .0769 and the only exact answer. Dense session
selection reached .0385. The prediction fails on evidence gain and
does not beat the strongest answer control. Dense emitted answers
on 2/8 unknown questions, every other method on 3/8. On ten
multisession cases the marked diagnostic recovered all annotated
sources in eight, but none contained the entire gold answer string
inside one window and the extractive reader scored zero token F1.
The result implicates both passage selection and computation of
answers from evidence. Marked annotations and literal-answer
checks are proxies for sufficiency and do not establish that a
stronger reader can answer every annotated question. Extra lexical
reranking cost 79 ms on average after the 1.41 s mean retrieval
step, which includes the reranker. A fresh independent update
evaluation now requires additional data or a predeclared reuse
protocol, given the exhausted update slice.

The continuation checkpoint and replay commands are recorded in
DELAY_TRANSFER.md. 140–143 investigate the separate delayed planning
gate; their synthetic outcomes must not be read as language results.

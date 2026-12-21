# Experiment 105 · Decision policies against the durable journal

Parent 153d948. Synthetic two-clock source and naturally phrased
confounders. 260 separate actor/target pairs per seed. No training on
test actors or template family. Calibrate one evidence source on a
prespecified reliability rectangle. Compare no-read, top-one temporal
BM25, and exact-addressed evidence using the same conditional decision
tree and one-read budget. An explicit authenticated approval arrives
later and carries the gold decision by construction. This is a separate
control, with a visible approval coverage schedule and no speculative
commit. It is an authority test, not a learned system.
Before approval, measure false writes, update recall and source IDs.
After approval, reopen SQLite and verify pre-ingestion, pre-effective
and current views with a separate truth calculation. Run four seeds
under stable and shifted signals. Predict exact read improves recall
at equal harm under stable reliability. Predict the stale reliability
policy violates that gate. Measure row counts and bytes excluding
temporary files after close. Timing will be reported separately.

add0608 results per 1,040 candidates. Exact committed 300/569 true
updates and 0/471 false in stable; shifted 211 true and 7 wrong.
Direct prior committed 88 true and 3 wrong in both. Exact used 603
reads in each. BM25 selected an irrelevant document on all 603 reads,
because it rewarded review keywords. This is a weak-query control.
Explicit deferred until approval and resolved 816 correctly.
All 8,320 policy/history checks and 32 integrity checks passed.
Exact spent 1,167,360 bytes across four stable databases versus
1,114,112 for direct prior. The files include different revision
counts. Several late oracle approvals masked earlier false writes.
Chronological correctness must include the pre-approval reads.

# 106. Strengthen the temporal lexical controls

Use an evidence-seeking query with target and evidence vocabulary.
Separate retrieval of support from interpreting that support.
Compare original query, strengthened query and strengthened query
with a held-out decoy vocabulary matching the evidence channel.
Exact-addressed evidence is an upper bound with a trusted pointer.
All searches use the same time-filtered three-document window and
return one row. Use four new seeds. Predict query wording accounts
for some of the gap, with the strengthened method failing when
evidence language is shared by confounders.

c7a674a. Stronger query read 602 rows, selected 312 irrelevant in
the original fixture and made 276 true and 13 false early writes.
Exact reference made 273 true and 4 false. The predicted decoy
worsening reversed: replacing the existing confounder removed
the term overlap that caused misranking, so the stronger query
recovered all 602 exact rows. Neither fixture establishes robust
separation. This result reinforces reliance on held-out retrieval
formats rather than a manufactured weak control.

# 107. Index the durable reads and measure their physical costs

Compare the existing SQLite schema and an actor-time-ingestion index.
Dedicated Linux CPU subprocess per configuration with SQLite defaults.
At 260 and 1,300 actor-target pairs, replicate with three seeds.
Record true workload counts, bytes, peak process RSS, elapsed wall time,
SQLite query plan and integrity. Continue to separate deterministic
correctness from environmental performance. Predict an index changes
the query plan, improves median wall time on the larger fixture,
and increases database bytes. Require identical durable decisions.

ba6530d. At 1,300 pairs the median wall time fell from .649 s to
.423 s (34.8%) and storage rose from 1,208,320 to 1,413,120 bytes
(17.0%). RSS medians 129,584 and 129,864 KiB include the Python and
SciPy runtime. At 260 pairs times were .0954 and .0947 s.
The index changed the targeted query plan and every measured
decision remained identical. Workloads are small and actor IDs are
unique per case. Next check crowded actors with no extra index.

# 108. Target-first journal read

Avoid materializing every active row of an actor when only one
target is needed. Preserve existing eligible row and revision
rules, both clocks and precise evidence references. Stress one
large actor with many targets, multiple unresolved claims, late
approval, competing revisions, and targeted withdrawals.
Compare existing reader and target-first reader on the same DB
to isolate the query change. Freeze two seed workloads and 1,000
and 5,000 distractor targets. Predict output equality and a greater
than 2x read speedup on the largest workload with identical bytes.
No change to the default reader until equivalence is checked.

32487c1. All 1,608 comparisons matched on the same databases.
At 5,000 distractors target-first took .00409 and .01391 s,
while the default took .00391 and .01259 s. Prediction rejected.
The small timings and fixed reader order make this weak performance
evidence. Retained the original output from the interrupted run
rather than overwriting it. No previous runner was active.

# 109. Counterbalance read order and vary history layout

Repeat with fresh deterministic SQLite histories. Vary sparse
(disjoint targets), shared (other actors use the same target), and
revised (many candidate and clarification events on the queried target).
Give identical cutoffs to both readers, compare exact views and digests,
and use ABBA order in each process. Expect little change on sparse,
but predict one layout exposes a >=20% difference at size 2,400.
No RAM or disk advantage attributable to a query on the same database.

0e917e0. All 1,440 queries agreed. Median baseline/new latency
ratios 1.001 sparse, 1.007 shared and .975 revised. The predicted
20% difference did not appear. Revised histories were still slower
for both readers. Prioritize when revision joins occur.

# 110. Resolve clarification rows lazily

Compare original reader and a reader that requests the latest
eligible clarification only when iteration reaches a pending
mention. Existing state resolution stops at a definitive mention.
The query is allowed to scan order keys, but avoids resolving
unneeded revisions. Repeat 109 histories and a dense all-pending
case, paired state hashes and ABBA order. Predict at least 20%
gain for revised histories and a regression in all-pending histories.

66de0e5. All outputs matched. Median baseline/lazy timing ratio
1.287 sparse, .973 shared, 1.133 revised and .373 all pending.
Revised did not reach the predicted 20%. The all-pending negative
result isolates per-candidate SQL overhead. Batch read candidate
revisions before falling back to the next batch.

# 111. Bounded batches for revision lookup

Precommit batch sizes 8 and 32. Reuse the same seeds and layouts
for paired timings, include a larger 4,800-case second seed pair.
Use one ordered revision query per bounded batch. Retain exact
actor, both clocks, offsets and withdrawal semantics. Predict
>=2x speedup over lazy in all-pending and no more than 20%
slowdown vs default there. Compare against frozen 110 timings
with machine noise acknowledged.

27e2d24. All 6,400 probes agreed. Batch 32 median baseline/batch
ratios were 1.064 sparse, .947 shared, .432 revised and .107 all
pending. Batch 8 was worse in revised and all-pending. On overlapping
2,400-case seeds both batches also lost to unbatched lazy. The
predicted gain failed. Test join order as a concrete mechanism.

# 112. Force reference-index lookup for bounded revision joins

Compare the actual SQLite plan for the batch query before and after
starting on clarification_ref. Use CROSS JOIN to retain that
join order. Force no additional indexes. Predict all-pending and
revised timings recover to within 20% of baseline under fresh
seeds and matched clocks. Assert identical bytes and results on
the same database. Use batch 32 only because it was faster in 111.

3ed9f35. The old plan started from every eligible journal row.
Forcing clarification_ref opened by reference ID, with exact state
and provenance agreement on 1,920 fresh probes. Median speedup
1.390 in revised, but ordered batches still ran 36.6% slower in
all-pending. The within-20% target failed. Keep original default.

# 113. Skip batching when no revisions could be visible

One coarse check for any visible clarification by candidate target
and actor can redirect low-revision histories to the original reader.
Compare ordered batches, the original reader and the hybrid on
fresh dense histories, including an unrelated actor's revisions.
Use an existence query that may conservatively route withdrawn
or future-effective rows to the batch reader only if other cutoff
conditions permit. Predict <=15% overhead on all-pending and
retention of most revised speedup. Exact replay required.

4ba7831. Fresh ordered ratios 1.363 revised and .737 all-pending.
Hybrid 1.026 and .996. It fixed the all-pending regression but
lost most of the revised-history gain, failing the joint prediction.
The 250 additional cross-actor probes agreed despite 512 unrelated
revisions. All timings include local wall-clock effects. No new
default reader and no claims on modern pretrained retrieval.

## Reproduce and resume

Run python -m unittest discover -q and python verify_journal.py.
The verifier checks exact deterministic counts, same-DB comparisons
and timing-free state digests. Add --full-profile to repeat the prior
performance workloads. Time and peak RSS are environmental observations.
All runs use hosted CPU and synthetic material kept local. No real
language or independent answer-level generalization established.

NEXT 114. Stop tuning query shape on these fixtures. Test a
correction-aware reader on independently written role and temporal
contrasts, including synthesized multi-session history with as-of
questions, recoverable corrections and open-ended abstention.
Before reading held-out examples, freeze the parser, matched temporal
BM25 window, shared answer format, one pretrained CPU baseline if
already available, and precision/coverage criteria. Score actual
answer accuracy and evidence separately. Keep unaffected prior results
and MULTISTEP.md gates intact. Preserve 50 held-out natural sentences
for final independent extraction after development.

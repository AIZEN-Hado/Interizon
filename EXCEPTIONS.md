# Versioned abstraction and exceptions

## 164. Partial-order override across independent role scopes
Freeze four seeds 16411, 16427, 16453 and 16469 and 135
new histories each. An applicable rule carries a subset of
known context predicates. Scope B overrides scope A only
if B strictly contains A. Two incomparable maximal scopes
with distinct values conflict, regardless of set size.
An explicit tombstone removes the local value only and
permits inherited defaults. Equal-time different local
values block that scope. Store append and effective time
separately in the existing indexed SQLite journal.
Controls compare latest effective rule across matching
scopes and maximum cardinality, with the same visible
history and same-tick conflict handling. Scan oracle uses
set inclusion rather than rule lookup. Predict identical
answer, status and cited source IDs under all snapshots
before/after visible revisions, and an unsupported assertion
on at least one baseline. Check all cases after reopen.
This tests structured semantics, not open-language rule
induction. Subset enumerator is exponential in queried
context size; the fixture has four active flags.

### Result 164
Frozen cae0e8a. Partial order matched 3,240/3,240 answer,
state and evidence tuples after reopen. Latest rule scored
2,871 exact states and made 126 unsupported determinate
answers. Maximum scope cardinality scored 3,174 and made
66 unsupported determinate answers. Some scopes with more
conditions are incomparable with a smaller scope, so
cardinality cannot stand in for containment. This validates
one explicit conflict policy, with no evidence about which
policy matches natural exceptions across domains. Next test
a sparse search against the exhaustive subset enumerator.

## 165. Pruned frontier in sparse context space
Freeze seeds 16517, 16539 and 16573, 180 materialized scopes
sampled from 16 dimensions, three context widths and 30
queries per width/seed. Compare exact subset enumeration,
SQL filtering of observed matching scope IDs with indexed
per-scope reads, and descending-cardinality enumeration
that skips any scope safely dominated by an already active
strict superset. Active same-time conflicts can shadow lower
defaults without authorizing any determinate claim. Future
rows and tombstones cannot dominate. Query on a single
SQLite snapshot and count per-scope history reads.
Predict exact state and proof equality and at least 25%
fewer probes than sparse unpruned at width 13. This counts
additional lookups after the SQL discovery scan, not wall
time or disk. The sparse query still scans a predicate's
indexed visible rows.

### Result 165
Frozen e672128. 270 queries matched exhaustive subset
and unpruned sparse controls exactly. At width 13, counts
were 737,280 exhaustive candidate probes, 5,284 sparse
scope lookups and 2,373 pruned (55.1% less than sparse).
Width 4 and 10 reductions were 45.2% and 56.8%.
Every width-10 and width-13 case returned conflict.
The lookup result does not establish real latency or
coverage on actionable broad queries. Add a workload
with both agreeing and conflicting rules, and a batched
SQL control.

## 166. Batched SQL latency on actionable exceptions
Freeze 16609, 16633 and 16657. Keep 96 stored scopes and
12 active context flags per query, three history versions,
and indexed storage. Test 26 queries per condition per seed:
all agreeing, mixed-conflict, or a strict dominating
exception. Use the same database and cutoffs. The control
uses a single SQLite query with grouped latest values,
same-tick min/max conflict checks and an anti-join to find
undominated scopes. Alternate timing order; time three
invocations each and check exact evidence equality. Predict
frontier traversal at least 1.25x faster on dominant
exceptions and within 15% of batched SQL on mixed conflict.
Report wall-time medians as host-local measurements with
source results checked deterministically.

### Result 166
Frozen a82ed7d. Across 234 cases, the frontier and batched
SQL returned identical decisions and evidence. Agreement
and dominant override were fully resolved, mixed scopes
conflicted. Per-seed frontier median was 2.89–3.27x
faster on the dominant overrides, 1.45–1.54x on mixed
conflicts and 1.32–1.49x on agreement. Both latency
predictions passed on this CPU. Database size and query
mix remain controlled. The SQL baseline's anti-join is
quadratic in active scopes; a stronger SQL reducer can
batch local state then use the same early dominance
algorithm in Python instead. Test that comparison when
historical versions and negative outcomes co-occur.

## 167. Stronger reducer at low and high history depth
Freeze seeds 16711, 16741 and 16763, 128 sparse scopes
and 12 query features, with three and 24 versions per
scope. Use coherent, mixed, overriding and later-withdrawn
rules, equal query contexts, and historical/known and current
probes. Improve the 166 control by batching effective visible
scope resolution in SQLite and finding undominated scopes
with the same Python order as the frontier, without an SQL
anti-join. Compare history lookup latency at the same indices,
alternating which path runs first. Predict identical evidence
and state, and a repeatable >=1.25x median frontier advantage
at the larger history depth. Timings remain local to this
write/read mix and lookup mode.

### Result 167
Frozen 1db371b. Across 384 probes, the stronger batch
reducer and frontier matched decisions and refs, including
resolved overrides before withdrawal and restored underlying
conflicts after withdrawal. At three versions frontier
was about 1.17–1.28x faster across seeds. At 24 versions it
was about 2x faster on each seed, passing the target.
The result depends on version density and scope
distribution. This is a local SQLite query-cost comparison,
with no physical compression gain claimed. Next validate
read atomicity under interleaved writes and historical
watermarks, since fast mixed-version responses are invalid.

## 168. Snapshot consistency during a competing write
Freeze seeds 16809, 16829 and 16861. Use two SQLite
connections to a WAL-backed journal and commit a complete
two-scope revision exactly after the reader has fetched
one relevant scope. No parallel experiments or overlapping
benchmark processes. Compare transactional read, unfenced
read with frozen ingestion watermark, and unfenced latest
read. Check the complete evidence tuple against both
consistent snapshots. Include a cross-cut artificial
conflict, true conflict resolution and override withdrawal.
Predict that transactions and historical watermark each
return the prewrite snapshot every time, and that unfenced
latest produces a result impossible in either committed
snapshot on some cases. Integrity of append-only history
is assumed for the watermark comparison.

### Results 167 and 168
167 frozen 1db371b. Median frontier advantages versus the
stronger no-anti-join batch control were 1.17x, 1.21x,
1.28x at three versions and 2.01x, 2.03x, 2.06x at 24.
168 frozen 4b9962c. Both read transaction and frozen
ingestion watermark preserved the earlier exact proof for
all 216 controlled interleavings each. Unfenced current-head
reads asserted 162 artificial conflicts, absent from either
committed snapshot. Two connections were interleaved at a
fixed point, so this verifies demonstrated failure modes,
not exhaustive multiwriter safety. Existing conflict status
lacks the actual contrary references; validate two-witness
receipts next.

## 169. Minimal conflicting evidence receipts
Freeze 16913, 16939 and 16971, 100 rule families per seed
and three cutoffs. A receipt identifies two exact source
IDs with contrary values on one or more maximal scopes,
with actor, context, effective time and ingestion fence.
No conflict receipt for agreeing or shadowed rules.
Compare against 164 status and the full set of distinct
maximal-scope candidates. Verify each witness against an
independent event scan, then append resolutions, reopen and
replay saved receipts. Predict exact conflict coverage,
resolution after newer facts without changing older proof,
and at least 25% fewer returned references in aggregate
than full conflict evidence. The receipt depends on a
trusted historical ledger and verified maximality; it is
not a stand-alone proof of absence or an integrity protocol.

The original 169 command completed, but review found that
it asserted unchanged old receipts without explicitly
checking the newer resolution. Added validation for both
the newer resolved decision and absence of a current
conflict receipt before retaining the revised output.

### Result 169
Corrected frozen code 1548479. The two-witness method
matched all 900 conflict-status decisions, verifying and
replaying 540 conflict receipts after reopen. It returned
1,080 references versus 2,760 distinct maximal-scope
references, 60.87% fewer. All 300 later overriding writes
resolved, while the previous receipts remained valid.
Reported savings count returned refs only and exclude
verification scans, contextual keys and the original
journal. The current witness generator still reads all
applicable history, so count savings do not imply latency
or on-disk compression.

## Replay and next experiment
Run python -m unittest discover -q and
python verify_exceptions169.py FINQA_TEST DENSE_DIR.
It checks pinned assets and replays 162–169 CPU-only.
Wall-clock timing fields are excluded from deterministic
comparison. The raw datasets remain local and outside Git.

NEXT 170. Improve witness construction using the validated
frontier rather than scanning every visible version. Compare
batched reducer evidence, full scan and frontier-certified
pairs under matching snapshots and grouped current/
historical queries. Include late ingestion, incomparable
scopes, tombstone conflicts, same-time duplicate uploads
and the WAL interleavings. Validate both payloads and exact
historical replay before asserting speed or storage gains.
Then test independently labelled natural exceptions on
held-out conversational sources with temporal BM25 and
dense controls. Preserve the sealed LoCoMo final slice,
pending delayed-regime follow-up and gates in MULTISTEP.md.

## 170. Indexed canonical conflict witnesses
Freeze seeds 17017, 17039 and 17053, 36 topics each,
with 24 historical versions per scope. Mix agreement,
incomparable overrides, equal-time null/value and
duplicates, and repaired conflicts. Probe historical
and current snapshots and replay saved receipts after
later writes and reopen. Compare full-version scan,
batched latest-value projection, and descending scope
frontier using at most two local rows for an active
scope (earliest latest event and earliest contrary
event). Those rows suffice for the lexicographically
first global pair of distinct values. Predict exact
canonical equality and a >=1.25x median frontier
speedup over the faster scan or batch comparator on
every seed. Verify reported pairs by independent scan.
The WAL interleaving is reserved for 171 to separate
query-plan performance from concurrent visibility.

### Result 170
Frozen f6f4871. All 324 queries agreed across scan, batched
scope state and indexed canonical witnesses. All 216
conflict witness pairs replayed after later writes and
reopening. Relative to the faster batched control, frontier
median latency improved 1.97x, 1.97x and 2.06x on the
three seeds. Pair identities matched, including when a
tombstone and a value conflicted at the same effective time.
This is matched local query latency, not a persistence
space gain. Check actual witness extraction under WAL
interleavings and mutable read fences before use.

## 171. Canonical witness snapshots under continuation
Freeze seeds 17107, 17129 and 17159 and four two-scope
families from 168. Interleave an atomic two-row write
after the first historical scope lookup. Compare a read
transaction, no transaction with one pinned evidence
watermark on the immutable log, and no transaction that
refreshes the watermark for each read. Compare pair IDs
with both consistent reference snapshots and verify
witnesses by scan. Predict that transaction and pinned
history always recover the earlier canonical pair or
absence, while refreshed continuation produces at least
one pair absent from both snapshots. This tests a single
controlled read/write schedule, not concurrent writers.

### Result 171
Frozen 9c07fc3. Transaction and one immutable watermark
matched the prewrite snapshot in all 216 scheduled
interleavings each, with 54 actual conflict receipts.
Refreshing the watermark at each scope emitted 216 pairs,
all absent from both consistent snapshots. This fixture
deliberately aligns the write between two scope reads.
For fresh paragraph-level evidence, use independent
ContractNLI annotation spans. This static document corpus
separates legal rule wording and exception roles but does
not test conversational state mutation.

The 170–174 continuation checkpoint, verifier and next
language experiment are in NATURAL_EXCEPTIONS.md. Natural
scope evidence research remains separate from the verified
two-clock witness semantics and delayed-simulation studies.

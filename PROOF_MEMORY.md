# BranchLedger proof-carrying memory

The immediate hypothesis is that memory should retain executable
evidence, with explicit authority over what is complete. The aggregate
slice implements a sparse role/slot encoder, bitemporal history,
an incrementally materialized current state, and a deterministic
rule executor. It is an experimental module, separate from automatic
natural-language memory writes.

| Tier | Representation |
|---|---|
| Working | Query-local manifest, running integer sum, and witness IDs |
| Episodic | SQLite append journal of actor, scope, item, effective tick and canonical payload, with ingestion ID |
| Semantic | Current per-slot effective tick, canonical value, source ID and same-tick disagreement bit |
| Procedural | Closed-set total rule with explicit abstention on open scope, missing operands or conflicts |

An admitted event becomes the sparse atom
`(actor, scope, item, tick, ingestion_id, canonical_payload)`.
Each ordered slot is a separate coordinate. A manifest is a sorted
set of item identifiers, written by the trusted scope owner in this
prototype. For each slot, resolve only events with effective time
and ingestion ID inside the query cutoffs, then select the greatest
effective time. Duplicate equal values agree. Different values at the
greatest time yield an unresolved conflict. A later timestamp can
resolve it. Tombstones make a required operand unavailable. Sum
integer cents only when the manifest and every required operand
resolve. Its evidence is the manifest and the operand source IDs.
No complete-set claim follows from a list of top-ranked documents.

Current writes update the journal and projection atomically. Historical
reads use the same raw index as the baseline and a snapshot transaction.
The projection takes one row per occupied slot. For E events, K slots
and m operands, the current rule uses m+1 indexed lookups,
O((m+1) log K) time plus m witness IDs. Historical lookups bound slot
search via the composite B-tree; visibility and equal-tick conflict
checks can scan multiple versions. Storage is O(E+K), and append has
two indexed writes on the projected path. Actual bytes must be measured.
No compact proof claim: m+1 witnesses may exceed the four-passage
budget. An executor can use them internally while the caller sees
the structured result and expands evidence as needed.

## 144A. Frozen validation claim

Use fresh controlled scopes with a complete manifest, an unrelated
actor, a late-ingested old report, a duplicate report, a same-time
contradiction, an explicit membership exception, and an unregistered
or missing operand. Use randomized ingestion with fixed 144-series
seeds and explicit two-clock queries. Compare a Python scan oracle
and same-rule indexed SQLite without current projection. Predict
exact answer and evidence equality at all cutoffs and after reopen.
For a 12,000-event size test, predict projected current reads beat
the indexed control median by at least 1.25x, reporting write cost
and total storage for both. The baseline has full structured inputs
and the same access to raw history. This is an architecture validation
under trusted typed inputs. It says nothing about open-domain parsing,
official answer F1, or the 30% full-storage savings gate.

### Result 144A
Frozen implementation 011f04b. All 1,944 distinct seeded queries
matched the independent scan oracle in both storage modes, before
and after reopening. A failed batch rolled back. There were 465
resolved totals, 673 open scopes, 553 missing operands, 142
conflicting operands and 111 conflicting manifests. In the
12,000-event benchmark, median query latency was 73.37 μs indexed
versus 38.66 μs projected, 1.90x faster. Projection used 6.35% more
disk and 2.47x write time. The exact answer control tied as intended.

## 145. Maintained aggregate and deferred provenance expansion

Tier 3 now optionally keeps a version-independent membership map
and per-scope sum plus the number of unresolved required operands.
An operand revision removes its previous contribution and adds the
new one in the same transaction as journal write and projection.
Manifest changes rebuild membership. A read emits a bounded-size
receipt containing scope, aggregate, reason and ingestion watermark.
One SQL statement reads both receipt and watermark. Expanding a
receipt replays the ordinary evidence rule at its original watermark
and checks result equality. Scope size is independent of receipt
size, not of the on-disk index or the fully expanded proof. Normal
callers able to trust the local store may use receipts directly.
They are not cryptographic proofs or evidence of extraction accuracy.

Freeze seeds 14509, 14527, 14533, 14557 and size seed 14593. Predict
all receipts remain exact after subsequent writes and reopen, with
oracles checking original answer and evidence; expect at least 5x
median answer latency gain and no more than 20% extra disk versus
the indexed current projection on 64-member aggregates. Compare
equal answers; direct control materializes explicit proof IDs, so
also measure receipt-plus-proof separately. Include batch rollback
and later contradiction, tombstone and manifest mutations. No
claims about quality on natural corpora.


### Result 145
Frozen code 8c1abb2. Exact replay of 1,584 receipts generated during
incremental writes, checked after the final write and reopen. Both
stores returned identical values across 960 queries. At 64
operands, projected answer plus evidence was 255.2 μs median.
Maintained answer receipt was 5.76 μs (44.3x faster on the answer
path), while receipt expansion was 587.6 μs. Rollup used 8.97%
extra disk and 2.00x write time. The speed result depends on lazy
evidence and is not a gain for users requiring all evidence
immediately. A conventional eager result cache was not measured
in this test. Experiment 146 adds that stronger comparison.

## 146. Strong cache control

Freeze seed 14641, 48 independent scopes of 72 items, 1,800
revision ticks and two transaction sizes (one and 32 updates).
Use exactly the same journal and projected current-head schema.
A conventional atomic cache recomputes totals once per affected
scope per transaction, returning the same watermark-based receipt.
Compare against incremental maintenance. Predict >=1.25x total
update speedup for singleton transactions and no substantial
median read difference (within 20%). Record the 32-update batch
separately. Compare every answer, status and watermark on the
same query sequence. This isolates contribution maintenance from
the generic benefit of materializing a result.

### Result 146
Frozen code a3cdbb8. All 1,893 compared receipts (including reason
and watermark) were equal. On singleton updates, incremental
maintenance took 182 ms total vs 934 ms for recomputation (5.13x).
On batches of up to 32, it took 196 vs 562 ms (2.86x).
The singleton read medians were 6.91 and 9.74 μs, outside the
predeclared 20% band. Both use one SQLite query and have the same
lookup shape; timing noise and layout/cache effects were not
isolated. Treat read differences between cached systems as
unverified. Incremental maintenance added 15.03% total disk.
The conventional recomputation control returned the same answer
and the same replay watermark. The measured contribution is
maintenance cost under this workload, not a new complexity class.

## Reproduction and next test

Use Python and SQLite. Run python -m unittest discover -q and
python verify_proof_memory.py. The verifier replays all three
experiments and excludes timing fields from deterministic equality.

NEXT. Test the boundary between natural-language evidence and
trusted scope closure on a disjoint independent dataset. Keep
closure labels out of the input. Use separate evidence-only and
trusted-manifest diagnostic tracks, fixed source budgets, a
shared exact executor, simple temporal BM25 and dense source
selectors, and human-verified evidence spans. Score complete
totals, contradictions and unsupported closure independently.
A source-selected association is never itself a scope manifest.
The delayed-action branch's pending experiment 144 in
DELAY_TRANSFER.md is unchanged by the aggregation experiments.

# CPU experiment report

## Reproduce

From the repository root with requirements.txt installed, run

    python scale.py 1000000
    python sql_compare.py > sql.jsonl
    python mdl.py > mdl.jsonl
    python stress.py > stress.jsonl
    python summarize.py
    python -m unittest -v

Use Linux for scale.py. Stored JSON lines have the original measurements.
Latency is sensitive to CPU scheduling, memory pressure and filesystem caching.
The benchmark does not include model inference or any user data.

## Two different million-event fixtures

The unique-key replay test restored 1,000,000 preference records in 21.43 s.
The journal took 40,816,640 bytes, with 1,147,088,896 additional resident
bytes measured after replay, excluding process baseline. This is not peak RAM.

The mixed-operation test uses 258 records per actor, four versions of 64
preferences and two directed edges. Remaining rows fill a separate stream.
Each engine starts with the same facts and processes five successive shuffled
batches of 2,000 operations, seeds 71 through 75. Each batch contains 700 current
queries, 400 historical, 400 full-category counts, 300 reversals and 200 two-hop
traversals. Write verification reads occur outside the timer. All 120,000 checks
matched a synthetic oracle across three scales and four engine configurations.
These are repeated checks on three shared workloads, not independent samples.

Median trial p95 in microseconds at one million initial events

| Implementation | Category | Write | Current | Historical | Two hops |
|---|---:|---:|---:|---:|---:|
| BranchLedger | 2.705 | 218.660 | 7.373 | 6.993 | 6.773 |
| SQL scan of current rows | 27.432 | 237.485 | 16.020 | 28.463 | 191.129 |
| SQL materialized count | 19.507 | 246.853 | 18.314 | 38.583 | 221.716 |
| SQL with Python count | 1.463 | 239.569 | 22.402 | 31.960 | 244.368 |

The 2x faster category gate failed against the simplest in-memory cache at all
three scales. The write gate passed. Only the SQL materialized mode maintains
the counts table on disk after setup. Other SQL variants ignore the initial
counts table after loading. The Python cache tracks one scalar per actor, since
the workload has 64 resolved binary preferences and only root queries.
BranchLedger also stores all intermediate nodes and evidence. This is a fair
specialized competitor for these queries, not a full substitute for the ledger.
The SQL graph join uses the history primary key, with no dedicated adjacency
index. BranchLedger uses in-memory adjacency sets. Do not attribute the graph
timing difference solely to encoding. The SQL control assumes monotone writes,
no conflicts and static links. Setup seconds include different work across
backends. Avoid comparing setup times as ingestion throughput.

## Lossless snapshot experiment

The codec selects a raw stream or fixed blocks of 8, 16, 32 or 64 bits, in
original order or with leaves ordered by training-only average linkage.
It picks the shortest projected size on training rows scaled to the deployment
batch including a 4-byte ID per reordered column. This is finite model selection,
not global optimization over trees. Within a block store its one-count k and
the combinatorial rank sum(comb(position_i, i)) for one-based i and zero-based
positions. The decoder inverts the rank. Positive and negative use one bitplane.
Unknown or contested states trigger a second bitplane. Each stream carries a
one-byte mode header. Both sides know the matrix shape. No random-access offsets,
raw history or dictionary are included. Snapshots are separate from live state.

Five seeds, 700 training actors and 300 held-out actors, 1,024 leaves. Each
ideal group contains 32 leaves. Each leaf independently flips the group bit
with the given probability. Every decoded test matrix matched its input.

| Flip probability | Median encoded bytes | Savings against 38,400 raw bytes |
|---|---:|---:|
| 0 | 11,297 | 70.6% |
| 0.01 | 13,153 | 65.7% |
| 0.10 | 26,458 | 31.1% |
| 0.50 | 38,401 | one extra byte |

At 10% flips, test variation and general compression controls give these
median sizes in bytes. The guarded result is the smaller of the candidate and
plain streams after encoding. Ordered zlib includes the order metadata.

| Scenario | Raw with header | Candidate | Guarded | Plain zlib | Ordered zlib |
|---|---:|---:|---:|---:|---:|
| Equal groups | 38,401 | 26,458 | 26,458 | 38,422 | 29,012 |
| Unequal groups | 38,401 | 32,630 | 32,630 | 38,422 | 30,585 |
| Permuted test columns | 38,401 | 45,504 | 38,401 | 38,422 | 42,518 |
| 5% unknown or contested | 76,801 | 44,436 | 44,436 | 53,749 | 45,946 |

The fixed block size happens to align with simulated clusters. Removing this
advantage reduces savings to 15% and ordered zlib wins. The 30% gate therefore
fails as a general claim. A storage win for a snapshot is not a reduction in
overall agent memory. Next compare uneven, real workloads with variable length
segments, baseline codecs, and incremental snapshot costs. Retain the fallback
when a previously learned order loses predictive power.

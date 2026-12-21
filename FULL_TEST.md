# Full test at 739aa5f

92. Freeze extraction scoring before opening the last preference slice.
Take its first 50 shuffled sentences at indices 1160 through 1209.
Gold is the first explicit current speaker preference with a named
target and canonical casefolded surface. Exclude group statements,
other speakers, counterfactuals, intent, and unresolved pronouns.
Input is the original sentence and speaker. Exact target and polarity
required. Score multiple returned targets individually, with incorrect
or extra definitive claims false positives and pending counted
separately. Compare default Ledger, bilateral and the 91 experimental
journal. Write all 50 and reopen SQLite before reading at each event's
historical and ingestion cutoff. No fabricated clarification.
Require 95% precision and 50% recall. Predict the narrow experimental
extraction grammar will fail the recall threshold. Keep 1210 onward
untouched. The implementing assistant serves as the only annotator.

92 results at fb299b5 and gold e2ef17c. The default recovered 0/7.
Bilateral recovered 3/7 with zero false positives. The experimental
journal recovered 0/7 with one false positive, "to" from an
infinitival clause. This fails both experimental gates. The small
sample contains zero negative labels and is unsuitable for estimating
population precision. Results are for exact frame recovery, not QA.

93. Contain the observed invalid target, without adding positive
grammar. Reject parser matches when the token is a grammatical
introducer such as an article or infinitival marker. Reject prefixes
of hyphenated terms, apostrophe compounds or digit decimals rather than
creating a different object. Compare on the same audit, therefore
adaptation. Require zero wrong "to" writes and exact reproduction of
the 78–81 fixtures. Read the frozen checkpoint parser for 92.

93. The adapted parser removed the false write and still recovered
0/7. All 75–81 score files reproduced. Coverage remains the blocker.

94. Add a local dense control on the original seven-conversation
retrieval split. Keep the original word BM25, context method and
equal five-turn budget frozen. Dense is 128-dimensional word/bigram
TF-IDF followed by truncated SVD and cosine, fitted to each
conversation's unlabelled text. Seed 94, seven SVD iterations.
This is a CPU latent semantic baseline. Pretrained sentence encoders
need a separate comparison. Primary measure is all annotated turns
present, secondary annotated evidence F1 and multi-session complete.
Use paired percentile bootstrap resampling full conversations 10,000
times. Predict context gains over dense diminish on multi-session.
No chronological past-only comparison on these questions because
their issue times are unspecified. This split was used before, so
the comparison extends an existing study.

94 at 22efecd. Context complete@5 600/1145, BM25 440, LSA 317.
For multi-session, 20/250, 8, and 7. Context minus LSA complete
gain 24.72 pp overall (seven-cluster bootstrap 22.48 to 27.39)
and 5.20 pp multi-session (1.87 to 8.81). Context evidence F1 .2181.
These scores exclude the 334 adversarial questions and 10 evidence
annotation failures. They cannot validate answer F1 or abstention.

95. Joint consistency under fresh streams. Freeze eight seeds and
check one file per seed before and after reopening. Independent
oracle scans rows in insertion order. Score role swaps, as-of
queries, simultaneous contradictions, 2–4-hop reaches, abstraction
exceptions and unknown leaves. Compare 64-state packed snapshot
to the minimal fixed-width 16-byte state array, both excluding the
shared external schema and journal. Report replay and compression
separately. Predict no oracle mismatch and no 30% reduction on the
continually mixed workload. No inference about long-horizon QA.

95 at 1807526. All 3,200 temporal probes, 432 multihop probes and
48 abstraction snapshots matched before and after reopening. Role
swap counted 201, unknown 1,211, contradiction 44, with overlapping
categories. Mixed snapshots used 816 bytes over 48 snapshots vs
768 bytes for fixed-width arrays. Homogeneous state used one byte
each. Journal and schema excluded, so this isolated result cannot
pass the 30% full storage criterion.

96. Compare temporal BM25, dense LSA and exact structured lookup.
Freeze a new synthetic type and timestamp confusion workload with
256 queries. Each sees only records inside both cutoffs. Both
retrieval controls use five raw records and a shared exact state
reader. BM25 ties prefer the latest event, dense ties use the same
rule. Indexed lookup can read all matching keys. Put same-time
contradictory facts and actor confounders in the corpus. Evaluate
current sign and exact provenance. Predict indexed lookup matches
oracle, and that dense and BM25 lose at least one complete evidence
set. This integrates retrieval and state reading for a known
synthetic key. It is not an answer-generation benchmark.

96 at 27936c9. Indexed and temporal BM25 tied at 256/256 exact,
including 130/130 contradictions each. Dense 138/256 exact,
147/256 sign, 39/130 contradictions, 98 wrong signs and 11 missed
states. No wrong nonempty answer on a gold-unknown probe. The
prediction about BM25 missed. Role terms and exact target words
make BM25 strong. BM25 fits only eligible rows. The fixed dense
basis fits the first 128 rows with a predeclared schema and filters
future rows at query time. Only symbolic workload validation.

## Gate verdict

| Gate | Status |
|---|---|
| Historical replay and provenance | Passed on tested structured histories |
| Controlled role swaps, contradictions, abstraction | Passed sampled oracle checks |
| Update accuracy gain of 5 points over strongest control | Failed on the known-key test. Tied temporal BM25 |
| Natural-language extraction 95% precision, 50% recall | Failed on final audit slice. Prototype missed all seven positives |
| Independent conversation answer F1 and abstention | Unevaluated. LoCoMo scores measure evidence and exclude adversarial queries |
| Storage improvement with metadata and journal | Unevaluated. Mixed snapshot payload averaged 17 bytes vs 16 |
| Latency and pretrained dense retrieval | Unevaluated in this audit |
| Independent multistep learning and delay/drift replication | Existing tests ran. Prior large simulator sweeps were outside this reproduction |

The full audit is a reproducible inventory of current evidence. One
labeler annotated 50 fresh sentences within previously used
conversations. The corpus-backed audit used selected data from
Maharana et al., LoCoMo, cited in CONVERSATION.md. The remaining
indices 1210 onward stay available. No guidance to enable automatic
memory updates follows from these experiments.

Run python verify_full.py ../locomo10.json with the original data
and requirements.txt. Excludes raw corpus and model weights from the
archive. Scores include no duration fields to permit exact replay.

NEXT 97. Broaden extraction around complete target spans on dev
only. Freeze independently written paraphrases before scoring.
Use early admission abstention and compare to bilateral with
matched output granularity. Apply the 95/50 gate to fresh annotated
sentences. After that, prioritize the independent
end-to-end benchmark with a shared reader, adversarial questions
and a pretrained dense CPU control. Execute experiments serially.

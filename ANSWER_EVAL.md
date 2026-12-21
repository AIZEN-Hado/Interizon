# 114. Answer and evidence under temporal and role contrasts

Parent ab6b039. Freeze the grammar and readers before authoring test
fixtures. Each record has an explicit event date and ingestion order
from the harness. Readers see the same raw text and cutoff metadata.
Question intent, actor/item and both cutoffs are supplied to all
readers, so question parsing is outside the experiment. Each method can
supply at most four records to the same deterministic answer reader.
Compare indexed exact target with an exact-token lexical filter,
temporal BM25 and temporal recency. Separately compare supplied event
frames to isolate the extraction ceiling. Oracle frames do not
participate in the primary comparison. Score exact answer, exact
gold evidence IDs and unsupported answers conditional on gold unknown.
Treat common-template examples as dependent. No pretrained model
found locally. Original dense LSA results remain frozen. Held-out
natural data untouched. Predict an indexed structured reader gains
at least 5 points on temporal update answers and 3 points on
multi-hop answer accuracy versus strongest control without
increasing unsupported answers. Use explicitly authored cases and no
randomness. Report direct and multi-hop separately.

bd56a8d, fixtures 7a59ea0. Structured filtering got 24/29 exact
answers and evidence. Temporal BM25 got 22/29 answers and 21/29
evidence. Updates 10/12 vs 8/12, multihop 3/6 for both. All
six abstentions correct. The supplied-frame oracle got 29/29.
Update prediction passed on authored fixtures, multihop failed.
The label "indexed" is historical here. The script reads eligible
rows from SQLite and filters them in Python. It does not test
index latency or an independently trained question parser. The
implementing assistant wrote these fixtures after parser freeze.
No independent annotation or population inference.

# 115. Full sentence parser for direct paraphrases

Extend preference and transfer frames using named subject and object
cues, and an explicit passive role swap. Keep a full-match boundary
for this stage. Teach a few grammar patterns from 114. Freeze
before writing a new fixture set. Include passive variants, delayed
corrections and unrelated negation, reported speech and hypothetical
actions. Compare frozen 114 and enriched parser with identical
selection and answer reader. Predict improvements at equal unsupported
rate. Report supplied-frame ceiling and evidence agreement again.

e530e0c, fixtures 887c72b. Expanded parser improved structured
filtering from 5/21 to 16/21 exact answers and evidence. Expanded
BM25 14/21, recency 16/21, supplied-frame oracle 21/21. Upgrades
mainly improve the shared parser for all controls. The structured
update advantage disappears against recency. Multihop 3/6 vs 2/6
BM25 and recency. No unsupported writes across four unknown queries.
Remaining examples include unhandled named direct speech and transfer
paraphrases. This is a small authored stress test with fixed answer
queries, no independent conversation-level scores.

# 116. Follow the transfer chain within the evidence budget

Use generated independent actor/item suffixes and a new stress
generator with delayed arrivals, unrelated same-object transfers
and missing prefixes. Freeze the expanded grammar. Compare exact
target filter, BM25, recency and indexed chain retrieval with the
same four records given to the answer reader. Chain starts from the
question's origin and follows chronological outgoing edges. It can
estimate whether a complete chain exceeds budget, in which case it
abstains. Ground truth is generator state, not parser output.
Predict a gain of 10 points on complete 2–4-hop chains with
no more unsupported answers. Score >4 separately. Report exact
evidence, not merely correct terminal holder. No unparsed subset.

db7a8b6. One valid cutoff exposed no rows. Fixed a benchmark-only
nonempty assertion before scoring. Chain got exact answers and
evidence on all 168 reachable within-budget cases versus 8 for
structured target/recency and 5 for BM25. All methods abstained
on all 141 unknown cases and 51 over-budget cases. Chain receives
normalized origin and object keys, has indexed access to the
journal and can inspect a fifth edge for overflow before returning
at most four to the answer reader. Top-k baselines rank raw turns.
No latency or retrieval-compute parity asserted. Next test
competing role assignments and explicit correction semantics.

# 117. Handle competing transfer reports and withdrawals

A valid transfer branch is determinate only when the earliest
visible outgoing timestamp has a unique recipient, after
withdrawals visible on both clocks. Withhold if competing records
tie on effective time. Preserve consulted withdrawal IDs as
evidence when those withdrawals resolve a fork. Compare plain
chain and fix on fresh seeded twins for conflict, delayed
withdrawal, reversed arrival and repeated owner. Four evidence
records total. Predict the guarded reader improves exact
answer/evidence without making unsupported transfers.

45c7cd2. Plain chain made 432 unsupported answers at unresolved
forks and got 140 of 288 corrected/revisited answers. Guarded
matched all 720 expected answers and annotated evidence IDs.
Gold unanswered conflicts deliberately require no witness output
in this fixture. Cases share one small graph shape with randomized
report order. Guard expects distinct transfer times for a
possession path. It does not model simultaneous relay or source
trust, and a global query builds eligible withdrawal metadata.

# 118. Natural transfer audit for the expanded preference parser

Freeze two first-person adapters before revealing corpus examples.
Direct adapter binds I to the actual speaker and runs 115's
full-clause grammar plus the previously frozen bilateral baseline.
Span adapter recognizes positive/negative first-person preference
verbs with a multi-token named target, rejecting quotes, conditionals
and unresolved demonstratives. Compare independent adapters and
bilateral. Evaluate 36 cue-selected LoCoMo sentences at 1210..1245
under original seed 3500. Record exact target and sign per sentence.
The author is also the grader, with annotations locked before
prediction. Require >=95% precision and >=50% recall. Predict that
span extraction increases recall, with likely scope errors.
Keep 1246 onward, including the reserved 50, untouched.

e6604bc and gold 3e85a20. All methods 1/3, zero wrong writes.
Neither adaptation generalized. Missed complex clause targets
introduced by how and when, including a discourse prefix and a
second clause. A 36-sentence sample with three positives cannot
establish precision. Keep the failed data frozen.

# 119. Attach a named clause target

Target how/when complements and retain a complete modifier span.
Accept a restricted causal discourse prefix and cut only a
recognizable subsequent independent clause. Keep unknown groups
and hypotheticals withheld. Test same slice as adaptation and fresh
1246..1271 with a frozen grader protocol before scoring. Compare
baseline bilateral, frozen span and new clause grammar. Require
at least one more exact hit without extra false writes. Preserve
1272 onward as the final holdout.

6289013 with gold 8a3b1a5. Adaptation improved from 1/3 to 3/3
without false writes. All models missed the sole positive in the
fresh 26 and abstained everywhere. Therefore the fresh prediction
failed. Natural examples came from Maharana et al., LoCoMo, as
described in CONVERSATION.md. Only the small cue-selected slices
were scored. Gold strings in this repo are limited paraphrase
targets and labels. No claim about end-to-end language performance.

## Reproduce and resume

Run python verify_answers.py /path/to/locomo10.json with the
original corpus and requirements.txt. Use python -m unittest
discover -q for the regression suite. Outputs in 114 to 119
exclude timings and can be compared exactly. No default journal
changes. All work remained local to the private CPU workspace.
No pretrained model or independent long-horizon answers evaluated.

NEXT 120. Rule tuning plateaued on natural preference clauses.
Set up an independent, licensed, answer-level long-horizon
benchmark with explicit as-of cuts and multi-hop answers. Prefer a
pretrained CPU encoder if available without paid infrastructure.
Freeze equal context windows, temporal BM25 and dense controls,
source checks, answer scoring and uncertainty before reading gold.
Keep the 1272..1321 extraction holdout until a stronger parser is
calibrated on development only. Compare correction-aware graph
retrieval with a graph-aware lexical control before claiming a
mechanism advantage. Broader MULTISTEP.md gates remain unmet.

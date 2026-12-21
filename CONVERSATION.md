# LoCoMo evidence study

32. Development on first three conversations only. Freeze the final method
before scoring the last seven. The outcome is complete evidence at five
dialogue turns per question. Compare word, character and blended BM25 with
speaker binding and neighboring turn propagation. Check multi-session
performance separately. The journal may defer unrecognized frames. Measure
the fraction and distinguish raw journal retrieval from formal state recall.

All 1,451 turns survived reopening but all remained pending. Of 382 eligible
questions, complete@5 counts were 147 word, 165 character, 168 blend,
187 speaker, 201 context. Only 2/76 multi-session questions succeeded
with context. Excluded 112 category 5 and three invalid evidence sets.
Next test a 0.55 multiplier per previously selected same-session turn.
Select by overall complete@5, breaking ties in favor of context.

33. Session discount dropped overall complete@5 to 176 and left cross-session
coverage at 2/76. Reject spread. Freeze context against word and blend.
Report secondary diagnostics for multi-session queries with at most five IDs
and conversation-resampled 95% percentile intervals for pooled differences.

34. Held-out evaluation after freeze at 57f4006

Use Maharana et al., LoCoMo, https://github.com/snap-research/locomo
(data/locomo10.json, Git blob pinned in conversation.py). Download separately.
Run from this directory after installing requirements.txt.

```sh
python conversation.py ../locomo10.json dev > dev.tmp
python conversation.py ../locomo10.json test > test.tmp
cmp dev.tmp conv_dev.jsonl
cmp test.tmp conv_test.jsonl
python conv_stats.py test.tmp
python -m unittest -q
```

Each conversation is an independent SQLite file. Read text only, no images,
captions, summaries or answer fields. Time is turn order. Questions see the
whole conversation. Measure inclusion of every unique cited dialogue ID in
five distinct turns. Exclude 334 category 5 questions and 10 with missing
or unmatched evidence. Keep oversized sets in the main denominator.
These scores measure annotation coverage. They cannot establish that a
retrieved turn suffices for an answer or that other evidence is invalid.

| Method | Complete@1 | Complete@5 | Complete@10 | Multi-session@5 |
|---|---:|---:|---:|---:|
| Word BM25 |244|440|513|8|
| Character BM25 |295|498|571|12|
| Blend |297|500|559|14|
| Speaker |357|549|609|20|
| Context |373|600|672|20|
| Spread |373|488|535|16|
| Questions |1145|1145|1145|250|

BM25 uses binary query features, k1=1.2 and b=.75. B is 0.45 times word
plus 0.55 times boundary-padded character 3–4 gram scores, each divided
by its per-question maximum with floor 1e-10. Context scores turn i as
(1+0.55 I_i)(B_i+0.22 sum B_j), j immediately adjacent in that session.
I_i requires exactly one known speaker name among query tokens matching
this speaker. Stable ties favor earlier turns. Dense score arrays require
O(questions × turns) memory per conversation, sorting O(Q T log T).
This offline prototype needs batching for long streams.

The pooled context gain over word was 13.97 percentage points (12.37 to
16.09), over blend 8.73 (6.89 to 10.55). Intervals resample seven whole
conversations with replacement 20,000 times, retaining paired results.
Seven clusters limit generalization. Context completed 580/895 single-session
sets. Of 250 multi-session questions, 127 retrieved zero cited turns,
103 partial and 20 complete. Even restricting to sets of size <=5 yields
20/230. Adjacent context contributed zero net multi-session wins over speaker.

All 4,431 test turns and 1,451 development turns remained pending after
reopening. Persistence passed, structured coverage failed. The lexical
fallback is evaluated in isolation. No dense comparison, calendar-time
reasoning, answer F1 or abstention evaluation in this round.

NEXT: on development only, annotate first-person preference assertions,
negations, hypothetical statements and reported speech independently of
the parser. Test speaker resolution and scope before promoting anything
from pending. Require >=95% precision and >=50% recall on eligible facts,
report sample counts and errors, and use fresh data for confirmation.
Keep the original held-out findings fixed. Revisit TIMING.md separately.

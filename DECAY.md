# What kills a memory? Learning from facts a machine can check

## Why this experiment
Why do coding memories fail? They are reused after they stop being true.
Why not expire a memory when its code changes? Tools already do that
(Memory Stale, memwarden, EA-Graph, arXiv 2608.04278). Why is that not
enough? "Impact Is Not Invalidation" (arXiv 2609.25130) showed that the
right question is whether this claim still holds, not whether the code
changed, and answered it by asking a language model about each claim and
commit. That question is theirs, not ours. It learns nothing from
history, covers one commit at a time and needs one model call per claim
per commit. Code-comment inconsistency work (Panthaplackel et al., AAAI
2021) learns from human-edited comments.

Hypothesis: Git gives unlimited free labels for facts a parser can check,
such as "accepts parameter timeout". A small engine trained only on
those can judge prose a parser cannot check, with no human label and no
language model. We found no earlier test of that transfer in a short
search; that is not proof of novelty.

## 204. Setup
mine204.py takes snapshots every 60 days since 2018 from pinned heads
(heads204.json), pairs each function with itself 2 to 24 months later,
and keeps up to three changed pairs per function. Facts die when the
parser no longer finds them. Statements are docstring sentences; one is
labelled dead when no sentence at least 90% similar remains. That label
is noisy: authors reword true sentences and leave false ones. Functions
that vanish are excluded, since any lookup detects them.

13 projects were used for design. 7 were cloned but not mined or read:
werkzeug, httpx, black, pydantic, matplotlib, scikit-learn, sqlalchemy.

### What design taught, including failures
- First version, trained on facts: AUC .709 on statements, worse than the
  size of the edit alone (.774). The transfer idea failed.
- Reading 24 cases gave two causes: many edits only add type hints or
  rename private variables, and prose shares few words with code.
- Comparing canonical code and learning word-to-code links raised the
  same training signal to .780 on real changes.
- Following ordinary words that are also names raised ranking inside one
  change from .668 to .685. Tuning stopped there.
- Age is uninformative once a function has changed (AUC .50 to .51).

## Frozen predictions on the 7 unseen projects, real changes
1. At least 90% of statements survive a real change to their function,
   and at least 20% of changed functions changed only cosmetically, with
   under half the statement death rate of real changes.
2. Age has AUC between .45 and .55 for statements.
3. The engine trained only on checkable facts has mean per-project AUC at
   least .02 above the size of the edit.
4. Inside one change, where edit size is .50 by construction, the
   equation trained only on facts scores at least .60 with the lower 95%
   limit above .55.
5. The fact-trained engine is within .03 AUC of the human-label engine.
6. Facts themselves: AUC at least .94.

Then, blind to labels and scores, one judge (Claude) reads 120 test
statements, half labelled dead, with the code before and after, and says
whether each is still true. 7. Engine AUC against that judgment is at
least .70.

## 204. Result on the 7 unseen projects
20,377 statements and 120,176 facts after real changes. Replay under a
different hash seed is byte-identical.

| Rule, statements | AUC | mean per project | inside one change |
|---|---|---|---|
| age | .580 | .557 | .500 |
| size of the edit | .680 | .672 | .500 |
| change shape, trained on docstring labels | .709 | .690 | .500 |
| engine, trained on docstring labels | .735 | .730 | .638 |
| **engine, trained on checkable facts only** | **.709** | **.696** | **.642 [.610, .674]** |
| equation, trained on checkable facts only | .656 | .644 | .647 [.615, .679] |

1. Held: 92.0% survive; 24.8% of changes are cosmetic, with .022 deaths
   against .080.
2. **Failed**: age AUC .580, above the .55 limit. Still weak.
3. Held narrowly: .696 against .672. It lost to edit size on httpx,
   sqlalchemy and werkzeug.
4. Held: .647, lower limit .615.
5. Held on the overall AUC (.026 below), but not on the per-project mean
   (.034 below). We had not said which one counted.
6. Held: .982. Not impressive: a removed name nearly decides it.
7. Held: .782 [.614, .942] against the blind reading.

### What the blind reading found
Of 53 judged sentences labelled dead, only 13 had become false; 40 were
rewordings of sentences that stayed true. Of 57 labelled alive, none was
false. So about 1.8% of statements became false after a real change, not
8%, and "expire whatever changed" would be wrong about 98% of the time.
arXiv 2609.25130 reports a natural rate of 1.8% for test claims too.

Edit size scored .632 on the same reading. The engine's lead of .150 has
an interval of [-.037, .356], so it is **not established**. To catch 10
of the 13, the engine would recheck about 17% of statements and edit size
about 43%; that threshold was chosen after seeing the answers.

Limits: one judge, a language model that may remember these libraries; a
display bug showed diffs before sentences (labels and scores were unseen);
120 sentences, 13 false; Python docstrings only.

## 205. Confirming the lead: frozen before drawing the sample
Why again? The number that matters, real falsehood, rested on 13 cases.
The engine, its training data and its features stay exactly as in 204.
We draw 130 new sentences from the 921 that were reworded or removed,
since the reading found no falsehood elsewhere. We skip sentences already
used, code examples, bare cross-references and diffs over 30 lines, so
that each can be judged. The judge sees the sentence and the diff only.

Among the 53 such cases in 204, engine AUC was .710 and edit size .516.
Smaller diffs make edit size less varied, so we expect less this time.
1. Between 15% and 40% of judged sentences are false.
2. Engine trained only on checkable facts: AUC at least .62, lower 95%
   limit above .50.
3. Its lead over edit size is positive with the lower limit above 0.
4. It is within .05 of the engine trained on docstring labels.
If 3 fails, the engine is not shown to beat the simplest rule and we say
so.

## 205. Result
125 sentences could be judged; 30 had become false.

| Rule | AUC against the reading |
|---|---|
| size of the edit | .684 [.581, .786] |
| change shape, trained on docstring labels | .692 [.598, .781] |
| engine, trained on docstring labels | .769 [.672, .859] |
| **engine, trained on checkable facts only** | **.760 [.650, .854]** |
| equation, trained on checkable facts only | .748 [.634, .848] |

1. Held: 24% are false.
2. Held: .760, lower limit .650.
3. **Failed**: the lead over edit size is .076 [-.054, .204].
4. Held: .009 below the engine trained on docstring labels.

## What stands and what does not
- Stands: a small model trained only on facts a parser can check detects
  false prose on unseen projects, and does about as well as one trained
  on thousands of docstring edits. The first version failed at this.
- Stands: about a quarter of a function's changes are cosmetic, and only
  about 2% of its statements become false after a real change. Expiring
  memories because code changed discards almost only good ones.
- Does not stand: that the engine beats the size of the edit. The lead
  was positive in both readings and not significant in either.
- Not a breakthrough. It ranks what to recheck; it cannot delete alone.
- Not tested: agent notes, other languages, functions that vanished, or
  whether an agent does better work with it. Both readings used one
  judge, who saw the same seven projects.

For the semantic tier this suggests: never expire on change; skip
cosmetic edits; order the rest by this score and spend expensive checks
(tests or a language model) from the top.

Replay: clone the 20 projects as bare repositories, then
`mine204.py REPOS OUT train`, `mine204.py REPOS OUT test`,
`decay204.py TRAIN TEST`, `score204.py TRAIN TEST judge204_key.json`,
`confirm205.py score TRAIN TEST judge205_key.json`.

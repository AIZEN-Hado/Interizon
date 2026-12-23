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

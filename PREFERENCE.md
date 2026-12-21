# Experiment 35
Use only the first three development conversations from CONVERSATION.md.
Shuffle sentences matching a broad cue list with seed 3500. Label the
first 200 for development, freeze before reading the remaining 160.
Index into pref_sample.sample, zero based. Missing indices mean abstain.
Gold is the first explicit individual current preference with a named
target per sentence, including embedded clauses and possessive preferences.
Keep articles, modifiers, infinitives and coordinated phrases. Exclude
group statements, omitted subjects, hypothetical wishes, past-only
preferences, questions, reports of others, bare pronouns and demonstratives
requiring context. Include "my love for" as evidence even in a past
narrative unless explicitly ended. Casefold, collapse whitespace, drop
terminal punctuation. A wrong target or polarity is both FP and FN.
Speaker must match the original metadata. Negative labels use prefix !.
Require precision >=95% and recall >=50% on the 160. Separately challenge
negation, quotes, conditionals and attribution with constructed examples.
No claims about uncued sentences, unseen conversations or production safety.

At 57231a9 development scored 13/13 correct out of 22 gold. The audit
failed with 2/3 correct out of 13. Index 222 had an incomplete infinitive.
Both sets lack true negative preferences. One annotator (the coding
assistant) saw the parser before labeling the audit. This is exploratory.
For clause targets, 230 and 233 state the act or subject, while "how it"
with an unresolved antecedent is excluded. Annotation is subjective.

# Experiment 36
Keep v1. Test v2 on all cue hits in the other seven conversations,
using the same labels and thresholds. These are fresh for extraction
but already used for retrieval, so never rescore the old retrieval test
with this revision. First freeze the revision. Use the same sampling
order with the conversation slice changed. Score paired with v1.

Sampling amendment before inspection: 1,322 candidates exceed the manual
audit budget. Label the first 200 after shuffle. Keep denominators separate.

36 results. A first scoring attempt loaded the wrong label file. Fixed
the selector and asserted gold counts before reporting. Frozen v1 found
8 of 27 with 10 predictions. V2 found 8 with 13. The greedy "why" rewrite
swallowed a negative self-report at 33. Added possessive matches at
102,113,118 had incorrect boundaries. Reject v2 despite 11/13 correct
with no false positives on the already inspected audit.

37. Start again from v1. Accept explicit first-person clauses after a
limited list of connectives and adverbs. Refuse unresolved pronouns,
incomplete infinitives and ambiguous lists. No possessive rewriting.
Compare with v1 on next 200 shuffled candidates at indices 200..399 of
the same seven conversations. Freeze before inspection. Same thresholds.

37 results. Both models scored 11/12 exact predictions and 11/26 recall.
The clause rule fixed the list truncation at 208 by abstaining, then
stored the intensity modifier with the target at 219. It gained 322 and
lost 392. Neither passed. The only negative at 296 was missed by both.
Do not enable automatic promotion. No default journal behavior changed.

## Reproduction
Use the same LoCoMo JSON and dependencies as CONVERSATION.md. Run
`python verify_preferences.py ../locomo10.json` to reproduce all six
score files and `python -m unittest -q` for regression checks.
Use `python pref_eval.py ../locomo10.json next v3` for one result.
Samples are sentence-level, with shuffle index as synthetic time.
Actual chronology and multi-sentence scope are untested here. Each
prediction is verified after SQLite replay. Actors come from speaker
metadata. The speaker score does not measure inferred identity.
The ground truth files contain selected target phrases from LoCoMo
(Maharana et al., https://github.com/snap-research/locomo).
Gold counts depend on judgments about a sufficiently named target.
For example, "their design and engineering" retains aspect names while
"holding them" lacks the object. Negated liking shares a code with
dislike, which loses the distinction between indifference and aversion.
Do not generalize from three negative labels or from cue-selected text.
The assembler and labeler were the same assistant, with no independent
adjudication. No confidence claim follows from these small counts.

NEXT: separate candidate spans from safe promotion. Measure exact target
in top three spans versus accepted top one. Preserve alternate boundaries
for coordination and intensity. Test whether this recovers targets or
whether the underlying predicate was missed. Train only on inspected
samples. Freeze on Git before labeling fresh indices 400..599. Keep
the same thresholds and require explicit negation tests. The old LoCoMo
retrieval comparison stays fixed. Check TIMING.md for simulator work.

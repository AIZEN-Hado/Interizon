# 38. Candidate span retention
Parent 7f67e9c. Freeze before labeling shuffled indices 400..599 on
pref_sample.sample(path,True), seed 3500, previous annotation policy.
Predict at least two more exact frames at rank <=3 than rank one and
at least as many as the deduplicated v1/v3/v2 union (same three-slot cap).
For single-frame writes compare the gated output with v1 on identical
input. Require >=95% precision and >=50% recall. Do not write candidates
to semantic memory. Same annotator, new sentences from seen conversations.

Frozen 6ab5ee8, labels 7c378e3. Run python spans.py ../locomo10.json.
V1 10/14 predicted, union 13 hits in 18 proposals, top one 16/19,
top three 17 hits in 26 proposals. Gains over union cost extra slots
in aggregate. Only index 590 recovered by alternatives. Prediction
failed. No candidates at 468,500,551,567. Gated 14/16 (87.5%),
14/21 recall (66.7%). Two wrong writes at 479 joint subject and
480 idiom. No gold negatives. Ambiguous generic targets include a book
and the game. No inference about generalization from this sample.

# 39. Scope challenge
Predict at least three false writes per 12 unsupported patterns for
the frozen gate. Compare with v1 and exact expected historical states.
Replay six assertions per key including two negative forms. Follow
each with an unsupported counterclaim. Test after reopening, including
event time, speaker, and evidence pointer. Count templates, not replicated
objects, as the source of variation. Deterministic order, no sampling.

2b0646a. python scope.py. All 144 direct assertions correct in both
models. Gate produced 48 false writes across four templates (joint
subject, attribution, doubt, written report). Only 96 histories intact
versus v1 144. This is an unacceptable regression.

# 40. Require a licensed left context
Predict zero bad writes and 144/144 intact on challenge 39 while retaining
at least 13 of the 14 correct accepted frames on the inspected sample.
Require first person at onset or following a small set of discourse cues.
Check unsupported idioms explicitly. Restore v1 and gate as controls.

49fa0f1. python licensed.py ../locomo10.json. 144/144 intact and
14/14 accepted on inspected sentences. These are adaptation results.

# 41. Test transfer without retuning
Predict >=95% precision and >=50% recall on 600..799, with as many exact
hits as v1 and fewer false writes than the gate. Same seed and policy.
Also require zero unsupported writes on new suffix retractions and
attributions, a scope direction absent from experiment 39.

bb09825 and labels e553313. Run python transfer_scope.py ../locomo10.json.
V1 6/14, gate 10/13, licensed 6/9, all out of 28 gold. New suffixes
caused 72,24,24 false writes respectively. Intact 12,60,60 of 72.
Malformed keys can leave the actual state intact while polluting the
journal index. Left-context licensing alone failed both gates and lost
four true positives. No deployment. Cue selection and single annotator
labels remain limitations. These are extraction scores, not answer F1.

# 42. Two-sided scope audit
On inspected 400..799 predict zero false writes on 39+41 templates
and at least 22 correct accepted frames (of 49) with >=95% precision.
Compare v1, gate, licensed, and a two-sided parser. Restore favorite
inversion and explicit clause joins, veto metalinguistic suffixes and
unresolved deixis. Check fresh stress patterns after freezing. Score
all bad keys as errors even if the old state remains intact.

61e9aec. python bilateral.py ../locomo10.json. 26/26 accepted of 49
and no bad writes on 216 pairs. Adaptation only. Manual vetoes can
memorize individual phrases. Test perturbations before trusting them.

# 43. Unseen scope forms
Predict at least one unsupported suffix still accepted despite 42.
Same order and six assertion forms. Precommit eight new templates,
including indirect speech and explicit retraction. Controls unchanged.

f0c9731. python perturb.py. Bilateral 48/96 unsupported writes and
84/96 intact. V1 60 and 72. Three of four failed patterns wrote new
malformed keys. The fourth overwrote the real state after a dash.

# 44. Known-key updates
Test two independent guards on repeated updates. Seed one positive
per speaker/item as prior trusted state at time -1, a favorable
assumption. Closed vocabulary admits only exact known targets. Tail
guard rejects dash suffixes. Predict neither alone suffices but both
together prevent all 48 errors. Compare same parsers without prior
keys for cold-start cost. No inference about open-domain discovery.

4d31c24. python guard.py. Of 96 pairs, 48 false writes unrestricted,
36 with tail guard, 12 closed, zero combined. Closed variants admit
all 96 valid updates only with complete prior knowledge. They reject
all at cold start. This static-key simulation shares a vocabulary over
replay, safe here only because seeds precede every update for each key.

# 45. Cold-start admission by corroboration
Compare immediate, closed, second distinct source, and second distinct
source plus changed surface predicate. All use bilateral and dash guard.
Predict two-source admission vulnerable to copied claims while diverse
forms reject copies. Test deliberate shared errors too. 40 worlds per
condition, each a fresh key, six template families, deterministic.
Evaluate after every prefix via known evidence and after clean replay.
A novel key must be supported at matching polarity. Once admitted,
updates are immediate. A singleton is valuable and abstaining costs
one miss. Never promote retroactively. Simulated sources are IDs only.

e123bd8. python confirm.py. Immediate admits all 160 legitimate keys and
80 false, closed none, two sources 80 true and 80 false, diversity
40 true and 40 false. All admitted true keys updated correctly.
Only six constructions with repeated object IDs, not independent trials.
Different predicates blocked copied errors and also true repetitions.
Correlated errors passed both gates. The simple predicate proxy is token
two only for these test forms. No promotion policy recommended.

# 46. Measure opportunity to corroborate in observed annotations
Predict fewer than 10% of unique speaker-target keys in the 400 audited
sentences have another matching polarity and target in a different turn.
Use manual targets as an oracle. Compare removing speaker identity and
using just the last token as a lossy control. Report collisions.
This estimates opportunity only in sampled sentences, not full histories.

c631214. python recurrence.py ../locomo10.json. 0/49 repeated, each
lossy variant yields one collision and no genuine repeat. Sampling
could hide mentions. Test all turns before dropping the strategy.

# 47. Full-dialogue surface opportunity
Predict fewer than half of 49 targets recur verbatim in another
same-speaker turn, even counting unsupported mentions. Compare any
speaker within the conversation, strictly later matches and bilateral
same-polarity re-extraction. No QA fields. No manual labels outside
the fixed set. Lexical repetition does not imply agreement.

d1d7113. python opportunities.py ../locomo10.json. Across seven
conversations 20/49 targets reappeared in another turn, 17/49 for the
same speaker, 13/49 later for that speaker. Just two had same-sign
bilateral matches elsewhere and one later. Token normalization ignores
case and punctuation. The first mention was oracle supplied, so this
does not measure successful double extraction. Reject mandatory
repeat confirmation for general preference memory. No default changes.

Reproduce with Python dependencies in requirements.txt and external
LoCoMo data pinned in CONVERSATION.md. The selected target fragments
in span_gold.json and transfer_gold.json are derived from Maharana et al.,
LoCoMo, https://github.com/snap-research/locomo. As in PREFERENCE.md,
the implementing assistant annotated before scoring, without independent
adjudication. No reliable statistical generalization. Run serially
`python -m unittest -q` and `python verify_spans.py ../locomo10.json`.
Git history contains the protocol freezes and each following commit
contains the prior result. These are CPU experiments. No new agent
benchmark or dense retrieval claim.

NEXT 48. Check clean HEAD, use new indices 800..999 only after freeze.
Test a single-observation provisional tier with exact source spans,
actor, polarity, event and ingestion times. Permit attributed evidence
reads without treating provisional facts as confirmed. Compare immediate,
closed, bilateral and diverse on matched replay with late corrections,
retractions and swapped roles. Predict fewer unsupported definitive
answers without losing more than two points of supported answer recall.
Report provisional and definitive answers separately, penalize blanket
abstention and test fresh suffixes. Preserve 1000..1321 for later.
Use MULTISTEP.md gates and keep the original QA holdout scores fixed.

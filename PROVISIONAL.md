# 48. Attributed evidence and current state

From 1d1edad. Predict fewer wrong definitive reads than bilateral while
losing <=2 percentage points of correct definitive recall. Count attributed
reads separately. Eight deterministic suffixes, 12 probes each. Exact
speaker, target, sign and active event pointer required. All stores share
SQLite and targeted withdrawal metadata effective at both time cutoffs.
Identity is the id of an earlier same-actor event, not NLP coreference.
Ties use later ingestion. Closed is blanket abstention. Diverse requires
another same-sign distinct source and different text on each read.
Immediate uses v1. Provisional demotes punctuation or long spans and
backs off to first span. A pending latest event shadows older facts.
No natural-language claims yet. Run python replay48.py.

f5cb191. Of 80 supported and 16 unsupported probes, bilateral gave
76 correct definite and 8 wrong definite, provisional 73 and zero with
14 incorrect tentative results. Immediate 73/14, closed 0/0, diverse
16/4. A 3.75 point recall loss fails the target. Because every late
suffix is false, preserving older claims may look artificially good.

# 49. Matched suffix counterfactuals
Predict keeping prior definite answers visible recovers false-suffix
recall but produces stale claims on at least half of genuine updates.
Add eight true continuations and eight false, each after an opposite
prior. Score exact current event, one answer per probe. Compare a narrow
rule that treats causal continuations as assertions and explicit
rehearsal/retraction as nonupdates. Deterministic, inspected patterns.

9e9d17a. python pairs49.py. Prior retained 8/8 old truths and missed
8/8 real changes. Shadow gave 8 correct and 7 wrong tentative answers.
Bilateral 12/16 correct definite. Narrow rule 16/16, likely memorization.
The rule is a diagnostic single-step read override, not a persisted tier.

# 50. Suffix transfer
Freeze six new paired surface forms. Predict the rule loses at least
four correct definitive answers versus bilateral on paraphrases.
No seed. No tuning on transfer. One prior and one later observation.

547e3d4. python shift50.py. Rule fell to zero definite, six correct
and six wrong provisional. Bilateral 6/12 correct definite. Prior
missed all real changes. Preventing wrong writes by deferral alone fails.

# 51. New LoCoMo sentences
Freeze before inspecting pref_sample indices 800..999, seed 3500.
Predict provisional reduces definite errors versus bilateral with
<=2 point loss in definite recall. Require 95% precision and 50%
recall, as before. Exact actor,target,sign and source span after
SQLite reopen. Single sentence, no matching against another event.
Immediate and bilateral controls. Retain 1000..1321 untouched.

117d30b labels 153263b. python language51.py ../locomo10.json.
38 targets incl two negatives. Immediate 13/15, bilateral 15/16,
provisional 9/10 definitive plus 14/16 tentative. Target 806 contains
unresolved "this". Provisional 888 truncates a list and 999 is idiomatic.
Definite recall loss 6/38, fails. The 23/26 pooled hits cannot be
counted as safe answers. Only 860 of two negatives found, tentative.
Labels by the implementing assistant after algorithm freeze, prior
PREFERENCE.md criteria. No independent human validation. Data fragments
from Maharana et al. LoCoMo. No original QA rerun.

# 52. Admit complete clauses, defer uncertain suffixes
Predict >=19 correct definite, <=1 wrong on inspected sample, while
keeping zero wrong definite in 48. Defend against overfitting by
rechecking 50. Require at least half of real changes definite in 50
and no unsupported definite. New experimental mode only. No new labels.

cafab5c. python audit52.py ../locomo10.json. 21/21 definitive of 38
on the adaptation sample. 2/5 tentative hits. Replay 73/80 and zero
wrong definite. Transfer 0/6 genuine changes definite, six incorrect
tentative. Failure persists. Do not enable.

# 53. Role and prefix stress
Predict admission accepts at least one false update when an apparent
speaker follows a reporting prefix, compared with bilateral. Eight
unseen reporting frames, mirrored Ada and Ben, opposite priors. Add
eight matched genuine claims. Historical evidence ID and polarity must
both match, including after reopening. Fixed cases, no seed.

56d0da8. python role53.py. Reporting frames 16/16 false definite
updates with admit versus zero bilateral. Provisional deferred all 32
cases, half wrong. The 21/21 apparent success did not generalize.

# 54. Intersect decisions
Require identical accepted bilateral and admission frames for definite
promotion. Keep others only as attributed evidence outside the state
view. Predict 32/32 correct in 53 but fewer than 19 definite hits in
51. Measure stale answers on 50. Compare to the prior bypass and
bilateral alone. This ablation uses no new training.

c073e7c. python audit54.py ../locomo10.json. 32/32 correct on prefix
cases, 80/80 supported and 16/16 unknown on replay. 15/15 definite
extractions of 38 gold (39.47% recall), eight additional correct and
three wrong provisional. All six real changes in 50 answered with stale
prior. Reject consensus as default. No main Ledger changes. SQLite
prototype uses one DB per policy. Evidence source offsets are Python
character offsets into raw sentences using the last surface match,
so repeated substrings can be mislocated. Time is event ordinal, known
is journal ID. Explicit structured retractions only. Synthetic probes
reuse templates, not independent sample sizes. Single annotator, same
seven conversations as earlier, fresh sentences only. No change to
the original QA scores or dense and temporal baseline gates.

Run python -m unittest -q and python verify_provisional.py ../locomo10.json
using pinned external corpus and requirements as in CONVERSATION.md.

NEXT 55. Keep 1000..1321 untouched until freeze. Replace silent prior
fallback with explicit pending-conflict status carrying both references.
Test whether a scoped resolver trained on prefixes and suffixes separately
can recover definite updates on unseen combinations, including repeated
targets and out-of-order corrections. Compare prior-only, bilateral,
intersection and abstention. Require fewer unsupported answers with
<=2 pp loss of supported recall. Report stale and tentative separately.
Preserve MULTISTEP.md goals. Check clean git HEAD and no other active run.

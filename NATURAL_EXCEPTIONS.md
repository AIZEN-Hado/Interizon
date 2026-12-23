# Independent natural-language exception evidence

## 172. Real clause retrieval with equal evidence budgets
Use the official ContractNLI test archive, retained privately
outside Git. Source https://stanfordnlp.github.io/contract-nli/.
Cite Koreeda and Manning (2021), ContractNLI: A Dataset for
Document-level Natural Language Inference for Contracts.
License CC BY 4.0 per the official site. This is a static,
human-annotated contract benchmark, not an agent conversation
or a legal decision. Span offsets define available candidate
boundaries but annotation membership stays outside retrieval.
Freeze seed 17231, one hypothesis pair per document, 20
documents per annotation label, targeting disclosures to third
parties and retention after destruction. Score four 80-word
windows per method. Whole annotated spans count as recovered
only when they fit into a delivered window. Controls BM25,
MiniLM and RRF. Experimental arm adds .12 to normalized
dense score for a prespecified exception cue. Predict
at least two more complete contradiction cases than dense
and at most one lost entailment case. Report annotation
completeness and retrieval limits. Not-mentioned examples
have no evidence spans and are not classified by the rankers.
Recency has no meaning for independent clauses in one static
document; use plain BM25 here.

### Result 172
Frozen 0b8bc89. On the 20 contradiction cases, complete
annotated evidence counts were BM25 eight, dense eight,
fusion 10, and exception boost eight. Entailment counts
were two, four, four and four. The cue boost failed its
prediction; it returned 36 cue-bearing windows for
contradictions vs 16 for dense and 30 vs 14 for
not-mentioned cases, while recovering fewer gold spans.
Syntactic exception markers are common without being
answer evidence. Use independently labelled training
spans to test a better ranker on new documents.

## 173. Span-supervised evidence ranker under true document holdout
Freeze seed 17341, 40 additional hash-selected test documents
excluding every 172 document. Assign one of the two hypotheses
by a second hash without consulting test annotations.
Train hypothesis-specific unigram/bigram TF-IDF logistic
span rankers on official train only (class-balanced,
liblinear, max 18,000 features, min document frequency two).
Official unlabelled offsets are common to every system.
Compare BM25, MiniLM, RRF, and the existing cue arm on
the same four-window budget. Predict the trained span ranker
adds three or more complete source cases across
entailment and contradiction vs the strongest existing
ranker, without losing more than one contradiction case.
This comparison gives the trained arm labelled examples;
the retrieval controls are zero-shot. No entailment label
prediction and no automatic memory promotion.

### Result 173
Frozen 94aeafd. On 40 new documents (20 entailments,
five contradictions, 15 not mentioned), trained span
retrieval produced 17 complete evidence cases versus
eight BM25 and RRF, three dense and seven cue. Trained
contradiction completeness was four of five versus
two of five for RRF, the strongest untrained variant.
The predicted margin passes. Only two known hypotheses
are tested, and training used matching labelled spans.
Evidence retrieval is distinct from deciding whether
a clause supports or refutes a rule.

## 174. Use independent evidence confidence as an abstention condition
Freeze seed 17429. Score both targeted hypotheses on all
23 remaining test documents unseen in 172–173. Train a
shared label classifier per hypothesis on the same four
BM25 windows and official train labels; match decoder
for dense, BM25 and trained-span contexts. Train span
scores on official train separately. Select thresholds
from .40,.50,.60,.70,.80,.90,.95,1.01 on official dev
only, prioritizing <=20% assertions on not-mentioned
cases, then correct sourced answers minus twice the
wrong assertions, then fewer unsupported assertions.
Compare raw classification, label confidence alone, and
minimum of label confidence and best span confidence.
Predict the joint gate reduces unsupported assertions
by at least 25% versus raw trained context while
retaining at least 80% of correctly sourced answers.
Compare the stricter control of confidence-only on
the same held-out cases. A no-assertion decision is
scored as correct for not-mentioned, but represents
abstention for runtime purposes. Any annotated support
is a weak evidence proxy; report incorrect sentential
assertions and lexical source matches separately.

The first 174 invocation stopped before scoring because
scikit-learn 1.8 rejects implicit multinomial liblinear.
Use explicit one-vs-rest binary liblinear models for the
label classifier. The binary span models, test split,
evidence gate and thresholds are unchanged.

### Result 174
Corrected frozen 5379d8a. 46 pairs over 23 fresh documents:
20 entailment, 10 contradiction and 16 not-mentioned.
Both calibrated thresholds were .50. With trained spans,
raw classification made 44 assertions (20 wrong, 17 without
any annotated support) and 22 correctly sourced assertions.
The joint gate made 10 assertions (one wrong, three without
support), retained seven correctly sourced answers, and
made zero assertions on 16 not-mentioned cases. Confidence
alone produced identical trained-context counts. The gate
met its unsupported reduction and missed its retention
target (7/22). With BM25 and dense contexts, joint gating
removed one additional unsupported output per selector
while retaining their eight and four sourced correct
answers, respectively. On raw contexts BM25 yielded 17
sourced correct and dense yielded 13. The annotation proxy
is weaker than support for the exact proposition. Reader
calibration and evidence selection are distinct failure modes.

## Reproduction and next experiment
Run python -m unittest discover -q and
python verify_witness174.py CONTRACTNLI_ZIP DENSE_DIR.
This checks pinned archives and local MiniLM hashes and
fully replays 170–174 CPU-only. It excludes wall-clock
witness timings from equality. Scikit-learn 1.8.0 was
used. Raw documents and model weights are outside Git.

NEXT 175. Factor evidence retrieval and stance. Train a
clause-level entail/contradict reader using only annotated
official-training spans plus matched irrelevant spans.
Use binary relevance to suppress irrelevant clauses before
pooling support and contradiction separately. Run a
predeclared new-hypothesis transfer test on employee vs
third-party disclosure and destruction vs conditional
retention. Exclude evaluation labels for new hypotheses
from training. State any document overlap with 172–174,
and acquire a genuinely fresh independent conversational
scope benchmark before an agent claim. Compare document
logistic confidence, matched retrieval budgets, and
annotated evidence diagnostic. Score abstention risk
at fixed correctly sourced coverage. Preserve sealed
LoCoMo extraction and existing temporal BM25/dense
conversational results. Delayed planning and broader
research gates remain open.

## 175. Stance transfer across hypotheses
Freeze seed 17543 and 30 hash-ranked official test
documents, scoring both employee sharing and destruction
at termination (nda-5 and nda-16). These hypotheses
are excluded from stance, relevance and document-control
training and threshold calibration. Train on prior
third-party sharing and retention hypotheses only.
Relevance sees annotated complete windows and four
highest lexical negatives per pair. Stance sees only
annotated windows and inherits the document's annotation,
a weak label for individual clauses. Compare pooled
stance, relevance-times-stance pooled by label, and
four-window document logistic control with the same
learned word/overlap features. Route each via BM25,
MiniLM, RRF or annotated-window diagnostic. Calibrate
each margin on official development documents using
source hypotheses only. Report overlap with older
experiments (all test documents were previously used
for different hypotheses) and sparse contradiction
counts. Predict joint clause scoring retains at least
80% of confidence-only document sourced-correct answers
on dense contexts while reducing unsupported assertions
by at least 25%. Also report matched held-out coverage as
a diagnostic curve, separately from deployed thresholds.

### Result 175
Frozen 7cb8a6f. 60 pairs on 30 documents already used for
different hypotheses; two contradictions, 28 entailments
and 30 not-mentioned. Official-development cutoffs were
1.01 for document and stance-only (all abstain) and .80
for relevance-times-stance. The dense joint system made
four assertions, two wrong and three without any
annotated source, and one correct sourced assertion.
With annotated source windows it made seven assertions
with one wrong and six sourced-correct. The predeclared
comparison to deployed document confidence is degenerate:
an all-abstaining control makes no unsupported assertions
and offers no positive sourced coverage to retain.
Unthresholded capacity was six sourced-correct for the
dense document classifier, 15 for stance only and 13
for the joint clause arm. This diagnosis separates a
real transfer ceiling and poorly calibrated refusal rule.
A further hypothesis-only holdout cannot establish a
new document-domain transfer.

For held-out dense contexts, a post hoc threshold sweep
requiring at least five correctly sourced outputs needed
23 unsupported assertions for document scoring, 11 for
stance-only, and 12 for relevance-times-stance. The
joint model made eight wrong determinate assertions at
that point versus 10 for stance-only and 27 for document.
This diagnostic does not select a deployed threshold.

## 180. Transfer to independently authored conversational NLI
Source: Welleck et al., Dialogue Natural Language Inference,
https://wellecks.com/dialogue_nli/. Official download mirrors
returned 404 or did not expose a usable data-server split.
The public file mirror pinned in asset180.json provided both
development and test. Despite their .jsonl extensions, files
contain JSON arrays; adapted loader after inspecting the
structural format, before scoring. No raw corpus is archived.

Freeze seed 18039 and 400 hash-selected test rows per original
label. Treat neutral as an abstention target. Shared input is
one labelled premise/hypothesis pair per example. Compare
the three ContractNLI-trained readers with and without
their frozen cutoffs against an in-domain lexical model
using the same pair features and fixed margin .25. Fit the
in-domain model on DialogueNLI development pairs after
removing any example that shares a normalized sentence with
the chosen test subset. Predict at least 10 accuracy points
over the strongest raw cross-domain reader for the in-domain
control; no new model tuning on test labels. Report false
support on explicit contradictions and missed conflicts
separately. This evaluates pairwise stance on supplied
evidence. There are no clocks or fresh retrieval selectors
in this diagnostic, and dialogue annotations do not establish
closed-world coverage.

### Result 180
Frozen 4466017. Sample 1,200 distinct test IDs balanced
over contradictions, entailments and neutral; fit the
in-domain control on 15,954 development pairs after
sentence-overlap exclusion. Strongest raw cross-domain
reader was document logistic at 426/1,200 (35.5%).
Clause and joint each scored 393; the transferred joint
gate made two assertions. The in-domain control scored
699/1,200 (58.25%, +22.75 points), clearing the
diagnostic prediction. It missed 257 of 400 explicit
contradictions and labelled 101 of those as entailment.
Its .25 margin gate reduced false support to 66 but
missed 319 contradictions. Pairwise transfer is poor
and the in-domain baseline establishes neither robust
stance nor temporal memory. Do not promote the
contract reader or the dialogue heuristic into live
write acceptance.

## Reproduction and next experiment
Run python -m unittest discover -q and
python verify_transfer180.py CONTRACT_ZIP DENSE_DIR
DNLI_DEV DNLI_TEST. The verifier checks all pinned
inputs and replays 175–180 serially on CPU. ContractNLI
and DialogueNLI are independently labelled corpora
with different source domains. No corpora or model
files are included in this checkpoint.

NEXT 181. Focus on false entailment for contradictions.
Freeze fresh DialogueNLI IDs excluding 180 and report
performance across provided relation types and
contradiction generation families. Test a trained
pairwise control with slot-aligned entity/attribute
features versus lexical overlap, excluding all test
utterances from fitting. Treat provided triples only
as a same-budget oracle diagnostic and report
unsupported coverage. Then build a retrieval-linked
evaluation with both temporal and ingestion cutoffs
while keeping natural text and synthetic chronology
explicitly labelled. Compare temporal BM25 and dense
on equal contexts and score update accuracy plus
unresolved conflicts. The sealed LoCoMo slice remains
reserved. Delayed planning next test should increase
coupled effects and planning depth instead of tightening
the same deadline fixture again.

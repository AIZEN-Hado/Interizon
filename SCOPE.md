# 62. Scope classification with held-out wording

Parent d12b661. Freeze before scoring. Eight authored groups with one
affirmative and one reported left context and one genuine and one
nonassertive right context. Each fold holds out the full group and crosses
its contexts with the empty context for both directions. 72 tests, 32
valid and 40 invalid. All models see the same normalized prefixes and
suffixes with exact boundaries supplied. Word unigrams and character
2–4 grams use train-only TF-IDF. Typed logistic pools direction-independent
function-word and shape features. Exact table and literal acceptance are
controls. Logistic parameters C=4, seed 62. Test cutoffs .50 and .65.
Reject if either side vetoes. Defer if either side is uncertain and the
other does not veto. Predict typed .50 correctly admits at least as many
valid combinations as word, with at least four fewer false admissions.
No dialogue annotations used. Groups reuse known examples from earlier
project experiments and are held out from this fit only.

10741ed results. At .50 typed admitted 22/32 valid and 8/40 invalid,
versus word 28/32 and 11/40. Prediction failed on both criteria.
At .65 typed kept 22 and reduced false admissions to one. Word kept
12 and admitted one invalid. Eight groups and 72 reused cross-product
rows give limited evidence. Transfer the fixed .65 typed configuration
to fresh pairs before considering a conversational evaluation.

# 63. Integrate scope scores with fresh replay

Eight new families, each crosses two contexts per side plus empty.
Use the same sentences and both clocks for all memory controls. Typed
.65 versus word .65 and .50, exact scope table, and definite-only
intersection. Train on all eight earlier groups. Mirror actor and sign.
Keep two measurements, one with supplied exact scopes and one using
extracted evidence. Require < bilateral wrong definite with no more
than a two percentage point drop in valid update recall. Also measure
false vetoes that silently preserve stale facts. No tuning on 63.

1cb6cf0. At the late read, typed .65 had 17/32 true updates, 20/40
correct priors, 10 wrong definite (eight stale and two false updates),
and 25 conflicts. Bilateral had 9/32 true updates, 36/40 correct
priors, and 27 wrong definite. Typed improved change recall but lost
8/72 correct overall. Word .50 had 55 correct and 17 wrong. With exact
evidence supplied, word .50 recovered 28/32 updates versus 21 from
extracted evidence. Typed unchanged at 17, but moved eight stale
answers to conflicts. Predictions depend on which recall is measured.
No natural dialogue slice opened.

# 64. Recover evidence for an established key

Fresh fixed forms, same training set and controls. For a known target,
recover a candidate only from an explicit I+predicate+exact known target
span. Reuse existing actor, event time and ingestion time filters and
structured retraction. Never trust the span alone as an assertion.
Compare extracted and recovered evidence under the same word .50 and
typed .65 classifiers. Prediction is <=2 percentage point loss in
correct definite recall versus bilateral overall while making fewer
wrong definitive answers. Also count wrong raw candidates and the
difference from the supplied-boundary diagnostic. Novel discovery
lies outside this intervention. Matched 72 rows as in 63.

37d3ddf. Late read with recovery, word .50 gave 30/32 valid updates
and 34/40 priors. It made eight wrong definite reads versus 28 for
bilateral, and had 64/72 correct versus 44/72. With extraction alone
the same model had 57/72 correct and 15 wrong. Typed .65 with recovery
had no wrong definite reads and 43 conflicts, yielding 29/72 correct.
The favorable result for word is limited to known keys and templated
assertions. Test embedded predicates and both polarity reversals next.

# 65. Nested clause stress

Same models and budget. Supply a known key but vary whether the
explicit I-predicate occurs inside another person's statement, an
inner negation, or the author's main clause. New fixed pairs.
Predict recovered word .50 misses or misclassifies at least one of
each valid and invalid type. Report wrong definitive and withheld
answers separately. Use both signs and check retraction plus wrong actor.

3172f08. Live word .50 kept 8/12 real changes and incorrectly accepted
6/12 unsupported claims. Typed .65 admitted 4 real, two false, and
deferred six of each. Both reached 14 and eight correct overall
respectively. Bilateral and intersection held every prior, 12/24
correct. All 24 cases restored the prior after explicit withdrawal.
The favorable 64 result did not survive nested scope. Counts mirror
12 patterns with two signs and do not represent 24 independent forms.

These four runs used hosted CPU. Synthetic journals for 63–65 were
in-memory SQLite and exercised temporal cutoffs, not persistence across
reopen. Earlier on-disk replay tests still cover reopen. The supplied
boundaries are a diagnostic, not a deployable control. Known-key
recovery scans eligible actor history for each query and has no
practical latency claim. No default reader changes. The last LoCoMo
slice and the original retrieval held-out evaluation remain available.

Run the four score scripts and compare their JSON with the saved
outputs. Run python -m unittest -q to verify regression tests.

NEXT 66. The recovery path found target spans but accepted quoted or
negated assertions in 65. Try a deterministic clause representation
that binds speaker and quotation source and stores cancellation
explicitly. Start with 65 as development, precommit two fresh
template groups with matched lexical cues and actual role reversals.
Compare recovery, same-parser rule ablation, word .50, and bilateral
under both clocks. Use SQLite reopen and carry both evidence IDs in
unresolved outputs. Keep 1160..1321 unseen until the synthetic gates
pass. The independent benchmark and baseline goals in MULTISTEP.md
still apply.

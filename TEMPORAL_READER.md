# Experiment 124 · Cite-or-abstain date comparison

Parent 3a4c74d and pinned assets in asset120.json. The development
partition includes binary event precedence questions about bikes,
devices and phone accessories. Freeze grammar using only development.
Use original question ID hash order indices 184 through 343, which
were absent from 120–123. Research-only routing admits explicit
two-choice first/earlier/later/last questions with literal options.
Produce one of the two options only with nonoverlapping supported
date intervals, one cited excerpt per operand. Treat session time
as an ingestion anchor and as a deliberately weaker comparison
control. Compare same four-window temporal BM25, MiniLM and fusion.
Add gold-marked windows as a diagnostic only. Official gold is
mapped to an option by deterministic token overlap with ties omitted
from exact scoring. Count emissions with both citation sessions and
both marked turns independently. Report answerable/hard category
coverage and false answers to gold abstention cases. Predict at
least one exact gained answer from source dates and no answer on
unsupported missing operands. Original free-form benchmark score
is not directly comparable to this typed subset.

92a2629. Typed accepted 10 of 160 questions. Nine mappable answers
and one abstention. Natural retrievers emitted zero with either
timestamp interpretation. Gold-turn session-time control emitted
one correct supported choice, while gold explicit dates emitted
zero. Prediction failed. Marked turns frequently contained
relative dates or one operand only. Typed scope itself limits
coverage and gold session IDs are not sufficient for exact
citation entailment.

# Experiment 125 · Represent relative dates as intervals

Expand date parsing with relative day/week/month/year expressions
and conservative approximate ranges, anchored in the message session
date. Same grammar, ranking, evidence size and support checks.
Compare absolute and combined parser on 124's sample as an
adaptation diagnostic and new indices 344 through 499 as frozen
evaluation. Predict at least one new correct natural answer and no
unsupported emitted answer on the fresh slice. Combined parser
emits only when both operands have nonoverlapping intervals.

ac3600f. Relative dates restored one gold-evidence answer on the
adaptation slice. In the fresh slice, nine queries passed the router.
Temporal BM25 and fusion with relative dates each emitted one correct
answer with marked-turn support. Their session-time controls also
got that answer. Absolute-date mode emitted none, and gold-turn
relative mode got two answers. At this sample size and overlap there
is no measured advantage over session time. Test operand retrieval.

# Experiment 126 · Match the budget while retrieving each operand

Compare whole-question temporal BM25 vs raw operand BM25 and
operand BM25 with a date bonus. Return <=4 windows from distinct
sessions. Round-robin allocation offers up to two windows per
choice before completing the budget. Both compare extracted dates
with the same reader. Predict operand coverage and correct answers
rise over whole-query control. Run over the existing 19 typed
questions as a diagnostic, not a new holdout. Score presence of
both lexically matched and both dated options separately.

babd15b. Each of the three retrievers got both names for 3/19
typed questions and both dates for 1/19. Each emitted the same
one answer with gold-marked citations. Prediction failed.
The issue includes window selection and narrow event attachment.

# Experiment 127 · Numeric comparison across evidence windows

Freeze on two development price-difference types. Evaluate "how
much more" questions with explicit compared entities, only dollars
with one amount per matched clause, and no currency conversion.
Use BM25, operand BM25 and oracle gold turns at four windows.
Hold out matching IDs at 184 onward, whose price answers have
not been scored by preceding typed date evaluations. Compute
exact decimal difference with both source clauses. Also run 96
seeded two-document controls with mismatched currencies, negation
and missing values. Compare untyped absolute difference with
anchored directional computation. Predict >90% exact on the
supported synthetic cases and fewer unsupported than naive.
Predict at least one correct answer on natural oracle evidence.

7c0f2c9. Scoped reader 96/96 exact decisions with zero unsupported
results vs naive 24/96 and 72 unsupported on controlled fixtures.
No eligible untouched natural question matched the narrow price
router. The natural prediction was untestable under that router.
Synthetic wording repeats four shapes and exact annotations carry
no evidence about real-language coverage.

# Experiment 128. Broaden comparison intent while keeping source checks

Freeze question patterns for differences between explicitly named
operands. Separate directional and symmetric arithmetic. Score all
previously unrouted comparison questions in the untouched numeric
slice. Require enough operand text and a dollar-denominated
official answer. Report unmappable answers and unsupported emissions
rather than silently dropping cases. Predict the broadened router
admits at least three questions and makes one correct supported
natural answer. Keep shared reader and evidence budget fixed.

116c59f. Expanded price router again admitted zero fresh questions.
Neither price experiment supports natural answer claims. This is
coverage failure, prior to reasoning. Stop tuning this tiny type.

# Experiment 129. Source scope even when numbers and dates match

Hold the given two operands and two windows fixed. Across 192
fresh seeded comparisons, mirror dates and operands under three
unsupported structures and one supported structure. Compare
relative125 as-is with a first-person completed event check that
rejects negation, quotation, speculation and reports. Freeze
before evaluation. Require zero unsupported answers and at least
90% recovery of direct cases. Test whether safe behavior on
exact syntax extends to varied verbs. Report per-layout outcomes
and keep source-scope assertions separate from date accuracy.

3339a1f. All 48 direct and all 144 unsupported exact fixtures
correct for scoped. Unscoped answered all unsupported examples.
This confirms that matching entities and date spans alone does not
establish a completed event. The whitelist covers all six test verbs,
so this stress test deliberately does not measure lexical transfer.
No natural evidence reader contract changed.

## Verification and resume

Run python -m unittest discover -q and
python verify_temporal.py CORPUS DENSE_DIR from the repo. Existing
asset120.json pins the models and benchmark sources for this
series. All six scores are deterministic with the pinned assets.
No raw corpus or models in the archive. Uncertainty remains large:
binary date results span only 19 of 316 original questions.
Missing predictions are abstentions, and exact choice IDs and
gold-marked turn checks are separate. Support via marked turns is
a proxy, not adjudication of the inference itself. These readers
did not establish a LongMemEval official-answer score.

NEXT 130. The handcrafted question routers have reached an open
language coverage limit. Test a small CPU instruction model as a
candidate operation and operand proposer using quantized local
weights only. Constrain a verifier to the cited turns and bind
actor, polarity, temporal interval, units and as-of clock.
Separate candidate availability from adjudicated inference. Freeze
on dev and select untouched question families independent of the
two-choice and price slices. Compare same-model direct answers,
simple abstention and constrained evaluation. If no model can
run locally within the CPU budget, reuse the available encoder
and build a blinded operation-and-evidence annotation sample
instead. Keep the final LoCoMo extraction slice sealed. Existing
answer, memory and storage gates remain open.

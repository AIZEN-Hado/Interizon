# Natural-language closure of totals

## 147. Fresh independent money scope audit
Freeze question-only money and aggregate routes and exclude previously
scored question IDs using the prior evidence logs. Compare four lexical
representative windows, up to 320 content words, chosen by temporal BM25,
MiniLM session scoring and reciprocal rank fusion. Include up to four
answer-marked windows selected by lexical score as an oracle diagnostic.
All experimental paths use the same exact integer-cents executor.
Evidence-only uses a same-turn explicit closure cue and rejects
hypothetical or approximate sentences. Forced closure fabricates a
manifest of all extracted operands, serving as a risk control. Freeze
the rules before reading any answer turns. A separate human-style
single-reader diagnostic will inspect answer-marked turns and verify
operand excerpts and whether the set can audibly be closed. Its
trusted manifest must be explicitly labelled an oracle input.
Predict at least one forced-closure result is unsupported or wrong
and expect cue-only runtime to abstain on most cases. Report numbers
of cases, unresolved, exact, unknown, unsupported closure, and exact
source spans. Case IDs and scored outputs only, with the original
conversation text kept outside Git. Small routed evaluation may not
have sufficient coverage for an independent quality conclusion.

### Result 147
Frozen ranker f1e9046. Full CPU replay produced the same output.
The query router included two non-money cases because “spent”
also applies to time. Preserve the denominator of six, with three
numeric money targets and one unknown money question. All runtime
selectors, including the answer-marked diagnostic, abstained in
evidence-only mode. Forced closure returned no values on the three
runtime shortlists. On marked sources it returned a correct $140
and an incorrect $520 for the $2,500 target. The third money case
had all marked turns among ordinary retrieved windows, but the
amount/scope parser extracted no operands.

A single reader reviewed the four money cases using the same
marked windows. Exact source excerpts were validated and recorded.
With explicitly named purchase entities, manual operands and
a trusted diagnostic manifest yielded $140 and $1,300. The
unknown question lacked a required item. For the third numeric
question the extracted mentions add to $2,500, but the conversation
does not establish that those mentions exhaust the category and
period. Record that value as an observed subtotal and abstain on
the complete total. The benchmark value and semantic completeness
therefore need separate measurement. This diagnostic is small
and uses oracle selection and manual grounding. No independent
automatic quality gate passes.

## 148. Direct item binding with narrowly bounded pronoun carry
Freeze fresh generated dialogue-like source permutations, seeds
14817, 14833, 14851, 14869. Give temporal cutoffs and the same
at-most-four notes and typed explicit-item list to all methods.
Use unscoped sum, exact in-sentence item matching, and the same
matcher plus a single preceding-sentence item for "it cost" or
"that cost". Use the persisted exact-time logic for the latter
two. Test open categories, other-role statements, same-timestamp
conflicts, older and future facts, duplicates, currencies and
modal or negated facts. Predict at least 10 points of supported
coverage over sentence matching without any increase in wrong
or unsupported totals. This controlled sample tests behavior
of explicit scope under newly written templates. It cannot
establish open-domain pronoun resolution or retrieval quality.

### Result 148
Frozen code 195839b. All 528 cases replayed under the typed scope
assumption. In-sentence matching resolved 64/192 supported cases
and asserted 32 unsupported totals after omitting a conflicting
pronoun-bound operand. Adding one-sentence carry resolved 192/192,
with zero wrong and zero unsupported results in this fixture.
Unscoped summation resolved none and emitted all 336 unsupported
totals. The gain is fragile if a previous sentence mentions an
untracked object or embeds another person's report. Test that
failure with disjoint items, frames and seeds before trusting the
carry rule.

## 149. Held-out antecedent frames and untracked objects
Use new item labels, sentence frames and seeds 14909, 14927,
14947 and 14973. Compare sentence binding, unguarded one-sentence
carry and a guarded carry limited to a whole preceding sentence
of singular first-person acquisition or item arrival. The
explicit item manifest and notes are identical. The fixture
includes authentic positives across four templates and unlabeled
other-owner or out-of-scope objects, quotes, modal and negative
clauses. Predict reduction of at least 50% in unsupported
answers relative to unguarded carry, with at least 75% of
supported results. Report generalization to the unseen acquisition
phrase separately. These examples are generated from frames, so
new random item assignments are not independent sentence families.

### Result 149
Frozen f4bc010. Unguarded carry resolved 128/128 supported
examples and issued 160 unsupported results; the guarded
version resolved 96/128 and issued 32, an 80% reduction.
The full 32-case loss was the unseen wording. Sentence-only
resolved zero and shared the 32 quotation failures. The latter
are caused by a period followed by a closing quote: the
sentence splitter can leave an amount outside the quote and
its item inside the quote in one segment. The carry guard does
not protect direct binding, so a distinct quote-boundary fix is
needed.

## 150. Quotation-scoped extraction
Freeze seeds 15013, 15029, 15047, 15061 with fresh labels and
mixed assertion/quotation frames. Compare the guarded baseline,
abstention on any note containing a double or curly quote, and
stripping the quoted span with a hard reset of discourse context
at either edge. Reject a note with unmatched delimiters in the
scope-aware method. Predict zero unsupported results on all
explicit quotation families while preserving >=90% resolvable
positives; include unquoted role leakage as an independent
challenge. Compare at identical item and note budgets. These
generated cases contain no prose from LongMemEval.

The first 150 invocation stopped at Python parsing because the
quotation regex contained a literal newline inside a single-quoted
string. No model ran and no scores were produced. Corrected the
pattern and replayed the frozen design.

### Result 150
Corrected frozen code bcdb96a. On 400 cases, the guarded method
answered 160/160 supported and 240 unsupported. Whole-note quote
rejection answered 40 supported and 80 unsupported. Scoped
separation retained 160/160 and reduced unsupported to 80. Both
quote-aware paths rejected all 160 explicit quote cases. Both
accepted the 40 unquoted third-person and 40 second-person cases
incorrectly. Clause scope and speaker identity require separate
checks. Do not enable these rules for production writes.

## Replay and next decision
Run the regression suite and python verify_scope153.py CORPUS DENSE_DIR
with the pinned corpus and CPU MiniLM in asset120.json. This
fully replays scans and counts from 147–153, including the seven
manual evidence offsets. Experiments 151–152 isolate delayed
planning and are logged in DELAY_TRANSFER.md.

## 153. Payment attribution before contribution
Freeze seeds 15313, 15331, 15349 and 15359 and thirteen new
sentence frames. Compare quote-aware lexical binding, explicit
first-person debit predicates with pronoun carry disabled, and
the same authority filter with singular carry. An accepted
clause must start with an explicit first-person payment or
“cost me” construction and cannot contain predefined attribution
or causal boundaries. No learned source or role labels. Human
fixture semantics distinguish speaker-owned spend from other
people’s expenses even inside a first-person narration.
Include known-rule and unfamiliar idiomatic positives, a
bitemporal correction and third-person/second-person reports,
quoted speech, and a third-party funding counterexample.
Predict 80% fewer unsupported totals than quote-scoped matching
and correct answers on at least two thirds of supported
templates. Record where syntax remains insufficient for payment
authority. Keep the independent money audit separate.

### Result 153
Frozen c7686fc. Quote-scoped lexical extraction recovered
200/240 supported totals and 240 unsupported; actor with carry
recovered 160/240 and 40 unsupported, exactly two-thirds
supported and 83.3% fewer unsupported. Actor without carry
recovered 120/240 and the same 40 unsupported. All 40 residual
errors were first-person purchase syntax explicitly funded by
another person. Semantic payer and grammatical purchaser
must be separated. Strict predicates lost the embedded genuine
first-person frame and all methods missed the colloquial debit
frame. The success reflects 13 templates, each reused across
random item pairs. Independent end-to-end gains remain unproven.

NEXT 154. Check explicit funding-source language and
same-entity reimbursement under temporal revision. Compare
grammar-only actor binding with typed payer, beneficiary and
source-of-funds slots and a simple whole-clause abstention
control. Track each mechanism's false approvals and coverage
under fresh independently written frames. Require independently
labelled conversations with adjudicated closure and equal-budget
BM25 and dense controls before an end-to-end claim. Reuse the
small 147 natural audit for diagnostics only. Preserve the
sealed LoCoMo slice and the delay branch's next investigation
in DELAY_TRANSFER.md.

## 154. Net payment and entity roles
Freeze seeds 15409, 15427, 15439 and 15463, 12 new funding
and correction families, plus before-ingestion views. Specify
the target as net personal expense, not merchant charge or
legal liability. The typed mechanism consumes separate payer
and refund-recipient roles, explicit source ownership, effective
time and an ingestion cutoff. Distinct price and beneficiary
rebate slots share an exact replay executor; newer records
replace older amounts in a slot. The fixture provides an
explicit list of items and a complete transaction log, enabling
a zero-rebate default. Compare the grammar actor and its simple
whole-clause funding-term abstention variant under identical
notes and cutoffs. Predict at least 20 points higher exact accuracy
than either control, and no unsupported totals on deliberately
incomplete or conflicting scopes. This is a small grammar
contract test, not real-world financial advice or corpus QA.

### Result 154
Frozen 9d25745. Typed attribution matched all 624 generated
queries, including 432 determinate answers and 192 abstentions.
Actor grammar and funding-term abstention each matched 336/624.
Actor grammar wrong/unsupported determinate outputs: 192/96.
Funding-word abstention wrong/unsupported: 96/0; filtering a
reimbursement hides a credit and can still give the wrong net
amount. The typed parser saw utterances written to its grammar,
a closed item manifest and log-level completeness. This verifies
executor composition, not parser generalization. Expense basis
was nominal personal outlay net of recorded item reimbursement.

## 156. Transaction identity and incomplete credit scopes
Freeze 15617, 15633, 15659 and 15679. Stress per-item rebate
replacement with installments, retransmitted events, identical
effective times on separate credits, retroactive revisions,
tombstones, wrong receivers, unknown delayed credits and open
manifests. Exact entity IDs are provided to all methods. Compare
replacing by item, identity-based aggregation that assumes a
missing manifest is exhaustive, and manifest-required identity
aggregation. Use identical cuts and independent scan ground
truth. Predict exact replay for the identity method and at
least one false determinate total for both ablations. Here a
tombstone means a required amount is unresolved, not an
authenticated withdrawal from manifest membership. No language
or payment authorization is inferred by this simulator.

### Result 156
Frozen 54fa379. Identity plus declared membership matched
792/792 independent scan queries, including 360 resolved
totals. Replacing by item matched 432, with 72 wrong totals
and 216 unsupported ones; independent installments were lost
or treated as conflicting, and missing credit slots vanished
from the effective manifest. The open-world variant matched
720, asserting the other 72 totals without authoritative credit
coverage. The observed behavior supports transaction identity
and explicit completeness as separate invariants. Source
labeling and manifest discovery remain open.

Independent cross-domain grounding experiments 158–161 and
the next language evaluation are in FINQA_TRANSFER.md.
Funding verification remains separate from automatic payer
recognition, scope discovery and approval.

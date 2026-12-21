# 75. Quotation attribution
Parent 2959a7a. Hold out each pair of reporting and reading verbs
in turn, with three actors including Priya outside the old roster.
Assume a detected quote. Parse subject, verb and first complement
type. Compare 74 with abstention, a complement rule and logistic
regression with and without types. C=4, liblinear, seed 75, cutoff .60.
Predict >=90% correct named and anonymous for typed. Fixed complements
repeat across folds. This deliberately isolates transfer across verbs.

029acb2. Typed and simple both 144/144. Verb alone and abstention
72/144, 74 scored 90/144. Shared context templates are sufficient
to solve this grid. Test matched prepositions under different roles.

# 76. Matched complement stress
Change nouns and allow the same preposition to introduce speech or
a physical text source. Both labels use each head equally. Predict
typed accuracy <=60%. Frozen 75 models and leave-one-pair-out protocol.

0019589. Typed and simple 64/128, 74 scored 76/128. Membership
of the third participant was unavailable to 74. No gain for types.

# 77. Full complement generalization
Use 75 and 76 for training. Match the preposition and hold out
both verb pairs and complement nouns. Add full lexical and character
2–4 gram scores. Also test a small manually specified inventory of
printed media, with a conservative unknown default if no source
cue is visible. Freeze the inventory before generating evaluation
phrases. Predict lexical generalization below 75% and count both
false naming and loss of real speakers. Require >=90% each to pass.

a4aeea7 and d350a55. Word and typed 64/128, character 44/128.
Strict 32/64 named, 64/64 anonymous. Permissive 64/64 and 32/64.
Authored contexts intentionally balance familiar and unfamiliar media.
The manual inventory is an adaptation aid. Repeated contexts yield
only eight distinct noun contrasts. All failed the joint threshold.

# 78. Keep attribution errors out of current state
Persist every recognized mention and its source offsets. Compare
three policies over identical rows. Flat accepts all mentions,
attributed accepts quotes named as the journal speaker, isolated
allows only unquoted claims into state. Explicit cancellation targets
the preceding clause. Test repeated mentions, same and other speakers,
uncertainty, delayed arrival and withdrawal. Predict isolation improves
over flat with all direct updates retained and both IDs on conflict.
Only explicit self assertions are authoritative in these templates.

20e369b. Live and late scoped isolation 12/12 vs attributed 6/12 and
flat 2/12. All 12 historical, withdrawal and other-speaker probes
correct per policy. Matched evidence includes (row ID, character offset).
The two conflict cases require both references. A quote about one's
own words is historical here. Scope can fail outside explicit marks.

# 79. Formatting shift
Predict isolation fails >=4 of 16 on indirect speech, alternative marks,
multiple clauses and explicit affirmation. Correct source offsets are
the occurrence attached to the active verb. Keep former tests frozen.

f71368a. All policies 4/16. Each lost all eight old-state cases, plus
four direct changes. Explicit pending cases passed. Parsing rather than
policy now limits performance.

# 80. Separate quoted object from quoted predicate
Keep offsets by normalizing marks character for character. Inspect
quotation depth at the predicate, bind explicit answer phrases to the
speaker, and recognize embedded reports and withdrawals. Predict >=14/16
on inspected shift while retaining 12/12 on 78. Require >=12/16 on
fresh scope and no wrong history reads. Unknown external source gets ?.

a41be57. Isolated 12/12 base, 16/16 adapted, 12/16 fresh.
"Convinced" and "Strike that" overwrote the prior. The fresh gate
on total correct hides 4/8 unsafe overwrites. The 80 parser sets
all quote origins unknown. Separate annotation quality from state safety.

# 81. Ambiguous scope under novel wording
Keep 80 as the control. Add pending status for unlicensed prefixes
or unexplained short following sentences. Mark a conflicting reference
pair for review. Predict fewer unsupported definite changes but a loss
of >=2 genuine changes on the new 16 mirrored cases. Measure wrong and
deferred separately. Retain exact-ID checks. No stochastic sampling.

40d60a8. Predicate-only accepted 8/8 genuine and 8/8 unsupported on
81. Cautious deferred all eight unsupported and four genuine. On 80
fresh it deferred four unsupported and two genuine. No automatic
promotion justified. All 78–81 runs use target tokens without spaces,
synthetic current self-report authority, read-time cutoffs, and
on-disk close/reopen. Offsets refer to the object, with raw journal
text retained. Single quote normalization in 80 can misread an
apostrophe. No test of open conversation generalization in this batch.

Reproduce from requirements.txt with python verify_relation.py and
python -m unittest -q. Git history records each freeze and subsequent
result. The in-process SQLite class is experimental. Use write for
mention insertion. No default Ledger changes.

NEXT 82. Start with held-out contrasts for delayed disambiguation,
using explicit reference to a pending event, its sign, target offset,
speaker and both clocks. Compare pending81, immediate, always prior and
a correction-aware resolver. Measure stale, unsupported, deferred,
false resolution, and full provenance after replay. Test spoofed
cross-actor references, corrections arriving out of order, reversals
and mixed target messages. Include cases without clarification.
Retain LoCoMo indices 1160..1321 until passing synthetic gates and
preserve MULTISTEP.md goals. Start at clean HEAD.

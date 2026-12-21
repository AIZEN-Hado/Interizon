# 55. Compositional scope and explicit conflicts
Resume 4c49239. Freeze before running. Build independent permission
tables from 16 isolated left and 16 right contexts in 49 and 53.
Veto if either reports non-assertion. Accept only two known permissions.
A novel opposing claim returns C and both journal IDs. Compare prior,
blanket abstain, bilateral and intersection. 256 combinations (64 valid),
opposite speaker distractor, late evidence and effective withdrawal.
Exact support ID plus polarity after reopen. Expect fewer wrong definite
than bilateral with <=2 percentage points loss of correct recall overall
and on genuine changes. Fixed templates, no randomness. Source suffixes
were seen in isolation so this tests recombination only.

3fa1c55. python conflict55.py. Factor 256/256 online and after late
arrival. Bilateral 224, intersection 216, prior 192, abstain 0.
Each non-abstaining parser recovered all historical and withdrawn states.
No unseen context in that grid. Test unseen suffixes next.

# 56. Suffix transfer
Use six true and six false suffixes from 50 with the same 16 prefixes.
No training on those suffixes. Predict factor protects against every
false overwrite but defers all genuine updates. Compare with word and
character 2–4 gram logistic classifiers trained on isolated 16 examples
per direction. Fixed C=4, liblinear, seed 55, default word unigrams,
0.5 threshold. All use identical evidence. Also test 0.6 confidence.

b3478a0. python suffix56.py. On 192 probes factor retained 96 correct
old facts, deferred 48 false and 48 valid updates. Word control 160
correct but 32 stale. Char 144 correct, guarded char 120. Reject all.
A C status prevents a false definite answer but is not a correct read.

# 57. Repeated targets
Predict last-match offsets fall on a second target for all extracted
rows with repeated nouns. Append a second literal occurrence to both
valid and invalid contexts. Require exact first claim offset, correct
current event and sign. Compare resolver before/after repetition. Use
8+8 known suffixes and unprefixed claims. No sampling.

fe90fc3. python repeat57.py. 15/15 extracted offsets wrong, seven new
incorrect definite answers. One invalid suffix is unparsed with or
without repetition. This is a separate failure from language transfer.

# 58. Bind source offsets to governing predicate
Opt-in subclass selects the first occurrence after a detected predicate.
Ignore only a trailing exact parenthesized repetition for context scoring.
Predict 15/15 offsets and 16/16 answers. Compare offset-only ablation.
Require correctness even with preposed target, testing against first
match. Keep original store and frozen audit reproducible.

bf79496. python binding58.py. Offset alone 15 correct spans but 15
conflicts. Both mechanisms 16/16 decisions, 15/15 extracted spans.
Preposed and repeated 8/8 versus 0 first or last. Eight identifiers
share one construction. Exact parenthesized repeats only. Check actual
frequency rather than extrapolating the synthetic gain.

# 59. Unseen conversational evidence
Freeze before annotating indices 1000..1159 in pref_sample, seed 3500.
Predict factor reduces bad definite answers but loses >2 pp recall vs
bilateral. Compare word control, intersection, and provisional. Every
sentence is isolated. No fabricated old preference. Require actor,
target and sign. P and C excluded from definite hits. Count multiple
target occurrences among extracted spans. Preserve 1160..1321.

376eb4c labels 961f20c. python real59.py ../locomo10.json.
30 targets incl one negative. Bilateral 10/14 definitive, intersection
6/10, provisional 7/10, factor 6/10 with 10/13 correct tentative,
word 10/16. No repeated extracted target. Both parts of the safety
gate not met (four wrong definitive unchanged and recall fell 13.33
points). Single assistant annotations, original LoCoMo target fragments
(Maharana et al.). Only first named preference scored even if a second
is also true (1123). Speaker from metadata. No independent conversation
or end-to-end answer score.

# 60. Candidate vs resolver ceiling
On same sample predict missing predicate outweighs wrong boundaries.
Compare v1, top three and an oracle over candidate union with the
provisional single-candidate ceiling. Then ablate entire resolution
stage by accepting a strictly scoped literal form and vetoing unresolved
references. Predict >=10 correct with fewer than four wrong definitive.
Adaptation only. No additional uninspected sentences.

4390c61. python ceiling60.py ../locomo10.json. Eight missing proposals,
three wrong candidates among eleven unrecoverable (no proposal can also
mean filtering). v1 8 correct, provisional 16, top3 oracle 18, union
oracle 19. Literal 10/10 on adaptation, only 33.3% recall. Counter
omits zero entries. Oracle hit counts are not safe promotions.

# 61. Negative control for apparent literal precision
Predict at least two false definitive types among six new trailing
reversals. Compare exact scoped, literal, and bilateral on first-time
claims including negation and matched genuine continuations. Fixed
templates with two signs. Count any definite assertion on nonclaims
as incorrect, including malformed keys.

ab90614. python scope61.py. Literal 12/12 valid and 12/12 false
assertions. Bilateral 6/12 valid, six false. Factor 2/12 valid, zero
false. No deployment. Scope detection is still the main barrier to
trusting literal hits. Six deterministic suffix pairs do not support
a population-level precision claim. Context parser splits before the
first I, which is inadequate for nested speech. Pending conflict
resolution is query-time only, backed by SQLite evidence. Reads scan
the active history for that key. Keep raw source spans and both clocks.

Reproduce all seven results using the requirements and pinned external
corpus described in CONVERSATION.md. Run python -m unittest -q then
python verify_conflict.py ../locomo10.json. All commits local only.

NEXT 62. Keep 1160..1321 untouched until freeze. Test scope as a
separate classification problem on cross-products of new reporting
verbs, genuine adjuncts and explicit cancellations. Use grouped splits
by verb family, same train-only vocabulary and evidence for all models.
Compare word/character logistic, literal, scope table and a pooled
typed token model. Check attribution before promotion, explicit
contradiction vs abstention, stale rate, and both clocks. Revisit
held-out language only after synthetic gates. Original agent gates
in MULTISTEP.md remain unmet. No changes to default Ledger.

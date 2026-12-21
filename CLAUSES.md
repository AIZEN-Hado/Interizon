# 66. Bind known-key claims to their reporting context
From 1a7a1a2. Use 65 as development. Store origin and disposition
per row in a separate SQLite table, then close and reopen. Score the
journal speaker only. Reported speech never directly updates another
person's state. Compare word .50, bilateral, recovery accepting all,
and two rule ablations. Predict >=20/24 correct online with fewer
false writes than word. Require all historical, other-actor and
withdrawal answers correct. Scores require sign and exact row. Two
directions per template, deterministic. Both clocks are exercised.

fd88744. Developer templates yielded 24/24 at late read versus 14/24
word, 12 bilateral, 12 unbound and 18 each ablation. This fit used
the wording of 65. Test scope locality with identical cues.

# 67. Matched contrasts
Two new fixed groups. Compare the same cues targeting an unrelated
proposition or the queried proposition. Half true updates. Predict
global cue matching will wrongly veto >=4 true updates in each group.
Both speaker directions. Same scoring as 66. Fresh at model freeze.

7da0999. Global matching falsely vetoed all eight changes in each
group. It retained all 16 priors correctly. Word scored 8+10, bilateral
8+10. Targeted withdrawal is common metadata across variants.

# 68. Local scope
Use nearest clause boundaries and attach bare corrections to the
immediately preceding sentence. Compare global, split-only and
split plus correction. Predict full >=28/32 on inspected pairs
and >=20/24 on 65. Check stored quote sources separately.

eea95b6. Global 16/32, split-only 28/32, local 32/32 and 24/24
development. Test if apparent source binding actually identifies
speakers. Prior decisions only required a disposition flag.

# 69. Attribution transfer
Use two new groups, matched role reversal of who spoke vs who was
addressed, and novel cancellation language. For direct quotes, keep
a reported statement out of current state even when the source is
identified. Require at least 75% correct origin IDs, >=12/16 correct
live judgments and zero wrong withdrawals. Compare local and global.

602c1e5. Local protected 12/12 quoted priors but identified the
speaker in just 4/12 cases. Novel corrections 8/16. All eight
reversed cases overwritten. For "I meant the opposite" the benchmark
assumes the original claim is withdrawn and the prior remains active.
Origin scoring directly calls the parser on the exact stored text.

# 70. Parse reporting subjects
Derive the reporting subject before or after a verb, binding I to
the journal actor. Leave unknown when ambiguous. Recognize corrections
attached to the preceding claim. Predict 12/12 speaker IDs and 16/16
corrections on 69. Test fresh inverted reporting order and punctuation
and expect >=75% on both fresh metrics. Evaluate the adverse case of
a single quoted clause embedded within a longer message.

9335bb0. Development 8/12 origins, 16/16 cancellations. Fresh
8/12 origins, 10/16 cancellations versus local 2/12 and 8/16.
The inverted pattern read "told Ada" as a second possible speaker
in "Ben told Ada". Both forms in development caused four misses.

# 71. Prefer preverbal subjects
Use the preverbal name when present and reserve inverted order for
post-quote fragments without that subject. Include regular past tense
as a candidate source when outside a quote. Test unseen verbs and
different names in mirrored directions. Predict >=10/12 origins
and measure ambiguity on non-reporting actions. A speaker must stay
unknown when only the listener is named. Explicitly check reopening.

018d75d. Reopened 71 preferred subject 12/12 new versus 0/12
control, but only 4/8 unknown correctly withheld versus 6/8.
Past tense admits actions like listening and smiling. Restrict a
generic subject to an adjacent attribution phrase and test harder
unidentified-source controls. The origin tests use the journal table
directly. The decision uses disposition, so accuracy alone cannot
verify speaker identity.

# 72. Adjacency constraint
Require attribution to be immediately adjacent to the quote, optionally
with one recipient. Exclude anonymous descriptions and action verbs
in intervening clauses. Predict all 8 former unknown cases withheld
and >=10/12 previous new. Fresh set tests whether anonymous speakers
can still attract nearby names. Include first-person reporting.

b12e35e. Adjacency hit 12/12 and 8/8 on earlier samples, then
6/8 known and 4/8 unknown on fresh examples. False names included
"Someone" and a sign reader. Prior method 8/8 and 2/8 on fresh cases.

# 73. Known participant roster
Use only supplied participant names and a small action veto. Evaluate
the ablation with roster alone, earlier samples and fresh mirrored
examples with unknown readers. Predict 8/8 former anonymous cases
and at least 6/8 fresh. Count loss on true reports separately.

b678f26. Roster plus action veto improved unseen anonymous to 6/8
but lowered known to 4/8 from 6/8. Global veto incorrectly blocks
real speech followed by a separate visual action.

# 74. Restrict veto to attribution phrase
Apply same action list only to the actual matched region. Predict
6/8 fresh known and 6/8 fresh anonymous in 73 without memorizing
discovered. Include paired new verbs with an adjacent relative clause.

345df2a. Phrase-only veto restored two true cases to reach 6/8
without changing unknown 6/8. New cases improved from 0/4 to 4/4
known and stayed at 2/4 unknown. The word copied still triggers a
wrong source. Tiny authored tests mirror directions and reuse
templates. Results support a scope-local decision on this grammar.
A fixed two-person roster is a favorable assumption. Quoted-source
scoring assumes a single mention and a known target. 66–70 test
current and past states on disk with explicit withdrawals. 71–74
score source metadata after reopening. No independent agent gate
achieved. Run python verify_clauses.py and python -m unittest -q.

NEXT 75. Pivot from individual verb fixes. Test whether a typed
relation between subject, verb and complement can reject sign reading
and retain actual speech using grouped verb holdouts. Include
ambiguous source abstention, third parties outside roster, multiple
mentions and scope-local corrections. Compare 74 and a simple
quotation-only abstainer. Integrate in bitemporal reads and verify
conflicts preserve both IDs. Keep remaining LoCoMo examples sealed
until synthetic gates pass. Maintain MULTISTEP.md criteria.

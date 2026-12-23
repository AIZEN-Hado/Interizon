# Grounding claims in the listener's reply

## Why this experiment
Why did natural-text memory fail in 183-189? Stance reading dominated
the error. Why? Each claim was judged as an isolated sentence. Why is
that not enough? In a conversation the text of a proposal does not say
whether it became true: "a table for 2 at 6" is a fact or a mistake
depending on the reply. Why not wait for a separate confirmation, as
in 193-194? The reply is already that confirmation. So the unit of
memory admission should be the pair (proposal, reply), and a proposal
should stay pending until a reply settles it.

## Data
Schema-Guided Dialogue (Google, CC BY-SA 4.0), from
github.com/google-research-datasets/dstc8-schema-guided-dialogue.
Dialogue outlines come from a simulator and crowd workers rewrote
them, so this is human-worded text over machine-planned conversations.
It is not a record of spontaneous talk. Raw data stays out of Git;
result files record a SHA-256 over the concatenated dialogue files.

## 195. Admission of assistant proposals on held-out dialogues
Design used train and dev only. The test split was downloaded and
hashed (7feacb4a...) but not read. Every arm receives the same
annotated proposals and the same annotated user-stated values, so
this isolates admission and says nothing about extraction. Each arm
runs on its own memory with its own errors. At every user turn, ask
for the current value of each slot mentioned so far or present in the
gold state. Abstaining on a settled slot is a miss; answering with
the wrong value, or on an unsettled slot, is a false memory.

Controls: latest mention by anyone; latest user statement; yes/no
keywords; the same classifier on the proposal alone; the same
classifier on the reply alone; and the full classifier with
proposals that expire after one reply. An oracle gives the ceiling.
The reply-only and keyword arms already use the pending design.

On dev the full arm scored .9229 accuracy and .0025 false memory,
against .8224/.1130 latest mention, .7603/.0042 user only and
.8923/.0297 reply only. Frozen predictions for test:

1. False memory at most 1%, and at least five times lower than
   latest mention, on all dialogues and on unseen-service dialogues.
2. Accuracy at least 5 points above both latest mention and user only.
3. Accuracy at least 2 points above proposal only, reply only and
   keywords, with 95% dialogue bootstrap intervals above zero.
4. Within 1.5 points of the oracle.
5. Expiring proposals lose at least 1 point.
6. Every historical read matches after the SQLite journal is reopened.

### Result 195
Frozen c3ed440, run once on 4,201 test dialogues (166,309 reads).

| Arm | Accuracy | False memory | Missed |
|---|---:|---:|---:|
| Latest mention | .8259 | .1092 | .0649 |
| User statements only | .7603 | .0057 | .2341 |
| Yes/no keywords | .8616 | .0272 | .1112 |
| Proposal alone | .8712 | .0181 | .1107 |
| Reply alone | .8865 | .0327 | .0809 |
| Pair, expiring | .8887 | .0066 | .1047 |
| Pair, pending | .9103 | .0079 | .0818 |
| Oracle admission | .9232 | .0018 | .0750 |

Wrong or unsupported memories fell from 18,162 to 1,314 against latest
mention. Accuracy rose 8.45 points (95% dialogue bootstrap 8.08 to
8.80), 15.01 over user only and 2.39 (2.21 to 2.58) over the strongest
control, reply alone. Predictions 2-6 held: 1.29 points from the
oracle, expiry cost 2.16, and all 46,116 historical reads matched after
reopening. Prediction 1 failed on its strictest part: false memory on
dialogues using only unseen services was 1.01%, above the 1% limit.
The +5 point gate against the strongest control is not met.

This is not a new principle. Dialogue state tracking has long used the
system's previous act. The result is that the project's memory failed
for want of it. Text was written over simulated outlines, where a
polite reply nearly always means acceptance. Why would that hold for
people? It may not, so test it on people.

## 196. The same model on conversations between two people
MultiWOZ 2.2 dialogues (MIT licence, github.com/budzianowski/multiwoz)
were typed by two humans. Score against the independently corrected
MultiWOZ 2.4 states (github.com/smartyfh/MultiWOZ2.4). All arms share
annotated agent proposals and annotated user-stated values, and one
spelling normalizer written on dev. Training uses uncorrected 2.2
states. Design used train and dev only; test files were fetched and
unpacked but not scored or read.

Dev already shows the transferred model failing: half of pending
simulated proposals are accepted but only about 5% of human ones, and
"great, thanks" is manners rather than agreement. Similar replies also
carry opposite labels. Why, then, must memory decide alone? Compare it
with asking the user one targeted question. An answer is simulated
from the annotated state and assumed truthful, and a repeated question
about one value is not allowed. No question's annoyance is priced.

Frozen predictions for test, thresholds fixed in ASK:

1. The transferred model loses to user statements only by at least 3
   points. This is a predicted failure.
2. Trained on human dialogues, automatic admission gains 1.5 to 4
   points over user only, but adds at least .5 points of false memory.
3. Asking by proposal type uses at most 1.2 questions per dialogue,
   gains at least 4 points over user only with at most .5 points more
   false memory, and closes at least 75% of the gap to the oracle.
4. It beats the same number of random questions by at least 2 points.
5. Reading the reply does not improve question choice at that budget
   (combined minus proposal within .5 points), and a rule with no
   learning, "ask when a venue is named", is within .5 points.

### Result 196
Frozen bc3d4bb, run once on 1,000 human test dialogues (48,681 reads).
"Gap" is the share of the distance from user only to the oracle.

| Arm | Accuracy | False memory | Gap | Questions per dialogue |
|---|---:|---:|---:|---:|
| Latest mention | .7570 | .2140 | below 0 | 0 |
| User statements only | .8783 | .0287 | 0 | 0 |
| Transferred from 195 | .8154 | .1186 | below 0 | 0 |
| Pair, trained on human dialogues | .9074 | .0367 | .54 | 0 |
| Random questions | .8914 | .0281 | .25 | .97 |
| Ask by proposal type | .9255 | .0290 | .88 | .97 |
| Ask when a venue is named | .9243 | .0290 | .86 | .90 |
| Ask about everything | .9304 | .0275 | .97 | 3.02 |
| Oracle admission | .9318 | .0272 | 1 | 0 |

All five predictions held, including the failure. The transferred model
lost 6.29 points to user only (95% bootstrap 5.64 to 6.98). Trained on
human dialogues, automatic admission gained 2.91 points but added .80
points of false memory. Targeted questions gained 4.71 points (4.35 to
5.08) with no detectable change in false memory (.03, -.07 to .12), and
beat equally many random questions by 3.41 (3.07 to 3.75).

Reading the reply did not improve the choice of question at this
budget (-.13). It helped only when questions were scarcer (+.51 at
about .75 per dialogue). A rule with no learning was within .11 points.
So the useful part is holding a proposal and asking about it, and the
simplest question rule is nearly enough. Questions receive a truthful
answer that the other arms never see, so gains over arms that do not
ask are the value of asking, not of a better model. The matched random
control is the fair comparison for the choice of question.

## 197. Remove annotated user values
Why trust 196 if user statements came from annotations? Read them from
the raw message instead. The agent's own proposals and requests stay
structured, because an agent knows what it said; the annotated list of
domains in each dialogue is also kept. A linear reader scores values
from a training lexicon, times, yes/no amenities and "don't care"
replies. Admission models are cross-fitted on read rather than
annotated values, and thresholds are unchanged from 196. Dev reading
precision was .9215 and recall .8356. The 196 test dialogues are reused;
their outcomes informed this design only through the decision to run it.

Frozen predictions for test:

1. Asking by proposal type gains at least 4 points over user only with
   at most .5 points more false memory and 1.3 questions per dialogue.
2. It beats equally many random questions by at least 2 points.
3. It closes at least 60% of the gap to oracle admission.
4. Automatic admission gains 1.5 to 4 points over user only and adds
   at least .5 points of false memory.

### Result 197
Frozen 805a8e9, run on the same 1,000 human dialogues (49,053 reads).
Reading precision was .9230 and recall .8385.

| Arm | Accuracy | False memory | Gap | Questions per dialogue |
|---|---:|---:|---:|---:|
| Latest mention | .7542 | .2219 | below 0 | 0 |
| User statements only | .7999 | .0308 | 0 | 0 |
| Pair, trained on human dialogues | .8317 | .0405 | .47 | 0 |
| Random questions | .8180 | .0303 | .27 | 1.07 |
| Ask when a venue is named | .8481 | .0318 | .71 | .96 |
| Ask by proposal type | .8505 | .0318 | .75 | 1.07 |
| Ask about everything | .8658 | .0289 | .97 | 3.25 |
| Oracle admission | .8677 | .0288 | 1 | 0 |

All four predictions held. Asking gained 5.06 points over user only
(4.68 to 5.43) and 3.25 over random questions (2.91 to 3.58). False
memory rose slightly, by .11 points (.03 to .19), so it is not free.
Automatic admission gained 3.18 points and added .97 false memory.

The first replay did not match: tied spellings were broken by set order,
moving scores by up to .04 points between processes. Ties are now
sorted. Two runs under different hash seeds agree with each other and
with the numbers first recorded. No threshold or feature changed.

## What is and is not established
Established here: an agent's proposal must stay out of memory until it
is grounded; acceptance learned from simulated talk does not carry to
people; and one targeted question per dialogue recovers most of what
admission can recover, with little learning needed to choose it.

Not established: that people answer such questions truthfully or accept
being asked; behavior outside English task-oriented booking dialogues; personal,
long-term or multi-session memory; or any gain from a stronger reader.
The MULTISTEP.md gates for multihop F1 and storage were not tested, and
against the strongest non-asking control the +5 point gate is unmet.
About 13 points of error remain even with oracle admission on raw text,
so reading user statements is now the larger problem.

## Reproduction and next experiment
Run python -m unittest discover -q, then
python verify_grounding.py SGD_ROOT MULTIWOZ_ROOT WOZ_DIALOGS_JSON.
The last is Taskmaster-1 woz-dialogs.json. MULTIWOZ_ROOT holds
2.2 train/dev/test folders, dialog_acts.json and v24/m24.zip.

NEXT 198. Why does reading lose 16% of user statements? Split misses by
values absent from the lexicon, references ("the same day"), and values
carried between domains. Replace the linear reader with a pretrained
one under the same frozen admission rule, and price questions with an
explicit cost and an answer-error rate. Use a dataset not opened here
for the next confirmatory test. DNLI and MiniLM replays need a
network that can reach huggingface.co.

## 198. Let the reader use wording variants and its own memory
Why did 197 miss 16% of user statements? On dev, 43% of misses had no
matching surface form. Some were wordings the reader never considered
("price isn't important", "southern part", "churches"). Others name
nothing because the listener already knows: "a taxi from the hotel to
the restaurant", "the same day". Beyond annotated statements, 255 dev
values were already known under another slot. A reader without access to
memory cannot recover them, whatever its size.

Compare the 197 candidate set, the same plus wording forms and open or
negative answers, the same plus typed values known from other domains,
and both. Memory candidates use only strictly earlier turns: the
agent's own proposals and first-pass readings, never annotations. All
four share one learner, training target (values newly entering the
state), admission model form and the frozen 196 question threshold.
"base" therefore differs from 197 in its training target. One extra
development look was spent; no threshold was tuned. The first attempt
was stopped by a time limit without giving a result.

Dev accuracy with questions was .8529 base, .8645 memory, .8689 forms
and .8818 both. Dev reading recall rose from .7998 to .8467 on a wider
denominator than 197. The test dialogues are the same 1,000 as 196-197,
so this is a held-out but reused set. Frozen predictions for test:

1. Both fixes gain 2 to 4 points over base with questions, with the
   95% interval above zero.
2. Forms alone gain at least 1 point without adding more than .3
   points of false memory at the upper interval end.
3. Memory alone gains at least .5 points but adds at least .2 points
   of false memory. This is a predicted cost.
4. Both fixes with one question beat the base reader storing only user
   statements by at least 6.5 points, adding at most .8 points of
   false memory.

### Result 198
Frozen 1c9c3fb, run once on the reused 1,000 human test dialogues
(about 49,100 reads per reader).

| Reader | Precision | Recall | User only | One question | False memory with question |
|---|---:|---:|---:|---:|---:|
| Base | .9649 | .8022 | .8006 | .8508 | .0316 |
| + memory lookup | .9587 | .8346 | .8172 | .8675 | .0350 |
| + wording forms | .9654 | .8141 | .8133 | .8644 | .0298 |
| + both | .9571 | .8470 | .8282 | .8794 | .0348 |

All four predictions held. With questions, both fixes gained 2.86
points over base (95% dialogue bootstrap 2.36 to 3.34) and added .31
points of false memory (.11 to .53). Forms alone gained 1.36 with no
detectable false-memory change (-.19, -.38 to .00). Memory alone gained
1.67 and added .33 (.21 to .47). Forms led on dev and memory led on
test, so their order is not established; both intervals exclude zero.

Together with one question per dialogue (1.04), accuracy is 7.88 points
above storing only what the base reader takes from the user (7.17 to
8.57), at .43 points more false memory (.20 to .66). That comparison
includes simulated truthful answers. Without any question the gain is
2.76 points. The earlier gate asks for +5 against the strongest control
without a rise in unsupported answers, so it remains unmet.

The first replay did not match. Facts learned in the same turn tied for
recency and set order ranked them, changing at most 15 of about 49,100
answers per arm. Ties now break by slot name. The table and intervals
above are from the fixed code, whose two runs under different hash
seeds agree. No prediction changed outcome.

NEXT 199. Why does memory lookup add false memory? A reference such as
"the hotel" is a guess about which one. Test whether an uncertain
reference should compete for the same single question as an uncertain
proposal, at a fixed total budget, with an answer-error rate and an
explicit cost per question. Confirm on a dialogue corpus not opened in
195-198 before changing any default.

## 199. How reliable is a human yes?
Why did 196-198 assume truthful answers? Because answers were simulated
from labels. Why not measure them? Call-center operators read orders
back to real callers and sometimes read them back wrong. Taskmaster-1
spoken dialogues (Google, CC BY 4.0) contain 5,507 such conversations:
crowdsourced callers spoke to a trained operator who typed replies.
This corpus was not used before. Conversations are split by ID hash
into 3,336 design and 2,171 test.

Restrict to times and counts, where a difference is unambiguous. A
read-back is an agent turn voicing three or more slots, two already
discussed. A slip is a voiced value differing from the caller's last
clear value with no sign that the requested value was unavailable, an
alternative was offered, or the caller was approximate ("around",
"after"), changed their mind or misquoted a listed option.

On design, about 33 cases were slips and about 7 were caught in the
caller's next turn. Those counts were judged with replies visible, so
they are only a guide. Correct read-backs were disputed once in 1,348.
When an operator asked again without voicing a value, callers repeated
the same one 58 of 66 times. Some of the rest are changes of mind.

Test protocol: the script prints each mismatch without the reply; slip
judgments are committed; only then are replies printed. One language
model (Claude) judges, with no second rater. Frozen predictions:

1. Under 40% of slips are caught in the next turn, with the upper 95%
   Wilson limit under 50%.
2. Under 1% of correct read-backs are disputed.
3. Open re-asks repeat the earlier value at least 75% of the time, with
   the lower limit above the upper limit for caught slips.

### Result 199
Frozen 9102f8f; judgments committed at c005db4 before replies were
printed. The 2,171 test calls gave 66 mismatches, of which 18 were
judged slips.

| Agent behavior | Outcome | Rate | 95% Wilson |
|---|---|---:|---:|
| Voices a wrong value | Caught next turn | 6/18 = .33 | .16 to .56 |
| Voices a correct value | Disputed | 1/876 = .001 | .000 to .006 |
| Asks again, no value voiced | Same value repeated | 39/46 = .85 | .72 to .92 |

Prediction 1 failed in part: the rate is under 40%, but the interval
reaches .56, not below .50. Predictions 2 and 3 held. No slip was caught
after the next turn. One slip had no later caller turn; excluding it
gives 6/17. Another was caught only after the caller asked to hear the
time again.

"Yes" therefore says little about a wrong value: in this sample a wrong
value was accepted about two times in three. Counting any unopposed
read-back as confirmation is the same error as counting repeated votes
in 194. The callers were paid, followed scenarios and lost nothing if
the booking was wrong, so people with real stakes may check more. One
model judged the slips. Open re-asks measure repetition, not detected
errors, and are not randomized against read-backs.

## 200. Is a yes a second witness?
Experiments 196-198 answered every question truthfully. 199 says people
often accept a wrong value they hear. Why? A yes only echoes what the
agent just said. In the terms of 193-194, it carries the agent's origin,
not a new one. An answer to an open question ("which hotel did you
want?") is produced by the listener, so it can be a second origin.

Re-score the 198 reader with its frozen question rule under four
policies. "Confirm" voices the proposal: a wrong value is rejected with
chance 1/3. "Open" asks without voicing it and stores the answer, which
is the settled value (or "none yet") with chance 39/46. "Agree" asks the
same open question but remembers the answer only if it equals the
proposal already held. Half of wrong open answers are assumed to echo
the proposal anyway. "Worst" uses the 199 interval limits kindest to
confirm (.5625) and harshest to open (.7178), with every wrong answer
echoing. Twenty hash-seeded draws are averaged.

These rates come from spoken order slips about times and counts, and
are applied here to typed suggestions of places. That is an assumption,
not a measurement; correct proposals are assumed always accepted. The
comparison is a simulation on the reused 1,000 test dialogues.

On dev, confirm gained 3.72 points of accuracy but added 2.15 points of
false memory; open gained 4.73 and added 1.32; agree gained 4.12 and
added .34. Frozen predictions for test:

1. Confirm adds at least 1.5 points of false memory over no question.
   This corrects the near-zero figure reported in 196-198.
2. Agree adds at most .6 points of false memory while gaining at least
   3 points of accuracy over no question.
3. Agree is no less accurate than confirm (interval above zero) and
   has at least 1.2 points less false memory.
4. In the worst case agree still has less false memory than confirm
   but is less accurate.

### Result 200
Frozen 963773a, run once on test and reproduced under another hash seed.

| Policy, about one question per dialogue | Accuracy | False memory | Missed |
|---|---:|---:|---:|
| No question | .8282 | .0336 | .1382 |
| Confirm, truthful (assumed in 196-198) | .8794 | .0348 | .0858 |
| Confirm, measured answers | .8668 | .0546 | .0787 |
| Open, measured answers | .8763 | .0466 | .0771 |
| Agree, measured answers | .8706 | .0369 | .0925 |
| Confirm, worst case | .8708 | .0483 | .0809 |
| Agree, worst case | .8601 | .0435 | .0964 |

All four predictions held. Under measured answers, confirm adds 2.10
points of false memory (95% dialogue bootstrap 1.86 to 2.34) and agree
.33 (.26 to .41). Agree is also .38 points more accurate than confirm
(.19 to .58). Intervals cover dialogue sampling only, not uncertainty in
the 199 rates; the worst case covers that, and there agree loses 1.07
points of accuracy while keeping .48 points less false memory. Open
without the agreement check is the most accurate choice (.8763) when a
false memory costs no more than a missing one.

Correction to 196-198: their gains from asking assumed truthful
answers. With measured answers the gain on this reader is 3.85 points,
not 5.12, and false memory rises by 2.10 points, not .12.

That people tend to agree with what they are told is well known outside
this project, and no literature search was done, so no novelty is
claimed. What is new here is a measured rate from calls and its effect
on this memory rule: a yes should not count as a second origin.

NEXT 201. Why should the agreement rule cost missed facts? When the open
answer differs from the proposal it is discarded, though it may be the
truth. Hold it as a new pending claim of user origin and look for a
second independent mention later in the dialogue before asking again.
Then test on people, not simulated answers: the same question in both
forms, assigned at random.

## 201. Does a second look help?
Why does agree still miss facts? One slip of the tongue discards a
correct proposal. On a mismatch, ask once more. "Recheck" keeps any
value that two of three sources share: the proposal and both answers.
"Strict" lets the second answer count only when it matches the
proposal, because one person repeating a mistake is still one origin.
The second answer copies the first with chance .5 (1 for recheck and .5
for strict in the worst case, so those two rows are not comparable).
"Same budget" spends the extra questions on more claims instead.

Recheck was designed first and strict only after its dev result, so
strict is a development choice. On dev, recheck gained .93 points over
agree but added .53 of false memory. Strict gained .30 and added .05.
The same simulated answers and reused test dialogues as 200 apply.
Frozen predictions for test:

1. Recheck is more accurate than agree but adds at least .3 points of
   false memory.
2. Strict gains .15 to .5 points over agree and adds at most .1 points
   of false memory.
3. Strict is no worse than agree at the same number of questions on
   either measure (accuracy interval above zero, false-memory interval
   not above zero).

### Result 201
Frozen 41c7fb0, run once on the reused test dialogues.

| Policy, measured answers | Accuracy | False memory | Questions per dialogue |
|---|---:|---:|---:|
| Confirm | .8668 | .0546 | 1.04 |
| Agree | .8706 | .0369 | 1.04 |
| Agree, more claims, same budget as recheck | .8704 | .0386 | 1.28 |
| Strict second look | .8734 | .0375 | 1.30 |
| Recheck, two of three | .8794 | .0424 | 1.29 |

All three predictions held. Strict gained .29 points over agree (95%
dialogue bootstrap .26 to .32) and added .05 of false memory (.04 to
.07), for .26 more questions per dialogue. At equal questions it was
.31 points more accurate with .11 less false memory. Recheck gained .88
and added .55. If callers always repeat their first answer, recheck
becomes plain open asking: its extra accuracy buys false memory from
one origin counted twice. These are small effects inside a simulation.

## 202. The same question to people, in both forms
Why trust 200-201 if their answer rates came from 18 slips in phone
orders? Do not: ask people. study/index.html is a five-minute practice
chat. Each volunteer types eight given plans, then answers one check
per plan: "I have 7:00 pm for the time. Is that right?" or "What time
was that for?" Form, held value (right or wrong) and detail (time or
count) are fully crossed within each person in random order. Nothing is
transmitted; volunteers may send a results code. The page says before
starting that something is withheld and explains the planted errors
before any code is shared. study202.py scores codes. A plan is excluded
when the volunteer's own request lacked the planned value.

Stop at 40 codes or on 31 January 2027, whichever is first, and analyze
once. No volunteer data exists yet; only simulated ones tested the
pipeline. Frozen predictions:

1. A wrong value is stored after a yes/no check at least 20% of the time.
2. Under agree it is stored at most 5% of the time.
3. The difference has a 95% person bootstrap interval above zero.
4. Open answers are correct at least 80% of the time.

Volunteers have no real stake, their own message stays visible, and a
convenience sample is not a population. If prediction 1 fails, typed
yes/no checks are safer than 200 assumed and its conclusion must change.

A short literature look found that independent corroboration before
trusting agent memory is an established idea, and that question form in
spoken error handling has been studied for decades. It found no paper
stating that a user's yes to an agent-voiced claim is not a second
origin, but two searches cannot establish novelty.

## 203. More real answers, without new volunteers
Why not generate answers for the 202 volunteers? A model playing people
would return its own assumptions, so 202 stays open until people take
it. Real answers that 199 did not examine do exist. "Numbers" repeats
199 on Taskmaster-2 (Google, CC BY 4.0), 12,219 recorded calls in five
domains, split by ID hash into 30% design and 70% test. "Choices" uses
Taskmaster-1 with the 199 split, on sizes, ride types, milk, crust,
seating and days, which 199 skipped. Its callers overlap those in 199,
so pooled intervals treat dependent calls as independent.

Design data were read with some replies from earlier work known. The
slip rule, blind procedure, single model judge and Wilson intervals are
those of 199. Test has 29 choice and 46 number mismatches. Taskmaster-2
is mostly recommendation, so few slips are expected there. Frozen
predictions:

1. In the new test slips, under 50% are caught in the next turn.
2. Pooled with the 199 test slips, the upper 95% limit is under 50%.
   This is the part of prediction 1 that failed in 199.
3. Under 1% of correct read-backs are disputed.

### Result 203
Frozen e89e1fc; blind judgments committed at 19cc829 before replies.

| Real answers | Slips | Caught next turn | 95% Wilson | Correct disputed |
|---|---:|---:|---:|---:|
| 199, times and counts | 18 | 6 (.33) | .16 to .56 | 1/876 |
| 203, choices | 13 | 2 (.15) | .04 to .42 | 2/1,136 |
| 203, numbers | 10 | 1 (.10) | .02 to .40 | 0/259 |
| 203 alone | 23 | 3 (.13) | .05 to .32 | 2/1,395 |
| Pooled | 41 | 9 (.22) | .12 to .37 | 3/2,271 |

All three predictions held. Two slips had no later caller turn; without
them the pooled rate is 9/39 = .23 (.13 to .38). Open re-asks repeated
the earlier value 55 of 65 times (.85, .74 to .91). Some judgments are
debatable, mainly where a caller named a time and the agent booked the
nearest showing. One model judged all cases, callers had no real stake,
and pooling was specified after 199 was known.

Exploratory update of 200 with pooled rates (channel203.py): confirm
adds 2.40 points of false memory over no question and agree .33. Agree
is .58 points more accurate (.36 to .80). With the limits kindest to
confirm and harshest to agree, agree is .57 points less accurate but
has 1.09 less false memory.

Published experiments on people agree in direction. Altered political
survey answers were detected no more than 22% of the time (Hall et al.,
PMC3622694), and most voters missed altered printed ballots in a
241-person study (Bernhard et al., 2020). They also show the limit of
the claim: 76% of voters who examined the printout noticed (arXiv
2003.04997), and people required to compare with a slate were almost
perfect (arXiv 2204.09780). People can check; mostly they do not.

NEXT. 202 still needs volunteers and is unchanged. Consider a third
form for a later study: an instruction to compare one named detail
carefully, since attention rather than ability appears to be the limit.

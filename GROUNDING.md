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

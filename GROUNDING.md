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

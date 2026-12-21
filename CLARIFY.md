# 82. Delayed decisions for exact mentions
Resume b5e700d. Structured references supplied by authenticated caller
are an experimental input. This code compares the supplied actor ID
with the journal's actor ID. It does not authenticate identity.
Only pending clauses can receive confirm, reject or pending revisions.
Newest visible correction by event time then ingest ID wins. Current
claim ordering still uses the original event time. A withdrawal can
hide the claim or its revision, with both clocks applied. Compare
immediate, prior, unchanged pending and linked. Score exact sign and
source spans. Correction audit history supplies rejection IDs.

82 protocol. Eight two-key histories share an initial preference,
a pending reversal and combinations of acceptance, denial, reopening
and withdrawal. Include a real newer reversal and a correction that
arrives after a newer effective decision. Score both keys across six
event-time cuts and every ingestion prefix after SQLite close/reopen.
Predict linked matches every oracle state and provenance, including
unknown and conflict. Use fixed scenarios and no stochastic draws.

0def114 fixture repair. A two-clause prior was marked pending by
experiment 81. Use two standalone prior writes and evaluate after both
arrive. 456/456 linked state and provenance, original 418 state and
417 provenance, immediate 189, prior 173. 40 malformed references
rejected before insertion. 228 visible decision histories checked.
Reused cutoffs and small histories are not independent examples.

# 83. Clarification language with an explicit selection
Assume the interface supplies a selected mention and the same actor
metadata. Compare exact explicit grammar, permissive keyword matching
and deferral. Predict exact grammar rejects all unsupported inputs
and accepts at least half the intended clarifications. Refusal means
no state change. Test mirrored actors, positive and negative priors,
quoted instructions, scope, and mixed target selection. No corpus use.

225c233. Exact grammar recognized 12/24 intended decisions and
abstained on all 16 unsupported messages. Keyword made 16 wrong
decisions. Both preserved offsets and left the second target pending.
The user interface supplies the selected mention. Free-text selection
remains open. Commands deliberately use a narrow explicit grammar.

# 84. Stale selection and concurrent revisions
Use the UI snapshot's most recent revision as a precondition. Predict
ordinary structured references still permit obsolete confirmations
or writes against withdrawn claims. A checked submission must reject
all stale snapshots and allow current selections, including a visible
withdrawal of a revision that restores the previous version.
Test multiple SQLite connections and same-time tie order. Delayed
offline events keep their separate append API for historical replay.

7fef17f. Guard rejected same-time stale revision, withdrawn mention
and withdrawn revision. It allowed current, future-only and unrelated
connections. Structured append admitted all six by design. Two
connections were used with serialized writes, no concurrency load.

# 85. Detect revision then withdrawal between reads

A revision may appear and disappear while latest ID returns to its
original value. Compare effective visible revision against a token
including the ingestion ID of the most recent relevant visible write,
including withdrawals. Predict the token catches the hidden change
and leaves a distinct key, speaker, and future-time write unaffected.

8615bd9. Latest-ID verification accepted all four cases, including
a reverted decision. Mention watermark rejected just the reverted
case. The token is checked at the submitted event time. If clients
change that cutoff they must refresh the snapshot. Token is not an
authentication mechanism. No simultaneous write benchmark.

# 86. Preserve the reason for each revision
Archive the unmodified clarification utterance, optionally with
caller-provided source. Verify shared offsets, two clocks, and a
withdrawn decision remain auditable after reopen. Keep compatibility
with structured callers lacking text. No automatic command extraction
in the journal API, since commands in 83 are experimental.

86. Reopened database recovered exact utterance and source at the
revision ID. Both clock cutoffs and withdrawal retained their earlier
semantics in regression. Incoming revision text is optional. All
work uses SQLite on hosted CPU and known-key synthetic templates.
No conversational holdout was opened. The broad agent gates remain
unmet and the experimental APIs require caller-authenticated actors.

NEXT 87. Separate reference selection from interpretation. With a
controlled set of active pending mentions, evaluate exact explicit
event/offset, unambiguous target names, and a nearest heuristic
against hard repeated-target, same-message and stale selection cases.
Require zero mistaken bindings before opening conversational holdout.
Add a temporal lexical control at the same context budget and record
how often no candidate can be resolved. Use the stored utterance as
replay evidence. Keep remaining LoCoMo data sealed until the gate.

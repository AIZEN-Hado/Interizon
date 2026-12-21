# 87. Select a pending mention
Parent 975b536. Authenticate the speaker outside this prototype.
Evaluate matching structured event and character offset, a unique
target rule, temporal nearest and BM25 over equal four-candidate text
windows. Explicit reference lookup and collision detection can see
all active candidate metadata. No text retrieval needed for exact
references. One exact active candidate required. Eight mirrored
namespaces of 14 probes with out-of-order timestamps and withdrawals.
Gold withholds when the input fails to select a single active mention.
Predict zero wrong bindings for the hybrid and nonzero for each
always-answer control. Report missed separately from incorrect naming.

631de5b. Hybrid selected 40/40 intended references and withheld
72/72 ambiguous or inactive probes. Nearest made 88 wrong bindings;
BM25 made 96. Both controls deliberately answer whenever the window
is nonempty. The same 14 patterns repeat across eight actor namespaces.

# 88. Repeated targets and natural-language qualifiers
Try explicit positive/negative qualifiers and message IDs with strict
full-string grammar. Test negation, quotes, unsupported multiple
selectors, same-row duplicate claims and bare target words in
non-selector sentences. Predict no wrong binding on this contrast
set while recovering references the prior rule defers. A selector
is a dedicated UI input, separate from the clarification wording.

49f29d5. Qualified had five correct references and eleven correct
abstentions. The original hybrid selected two correctly, missed three
and wrongly selected six. It treated target tokens in prose as commands.

# 89. Check selection again inside the write transaction
An intervening write can make a formerly unique textual selection
ambiguous. Its per-mention watermark remains unchanged. Recompute the
query inside the same SQLite write transaction and require the same
claim. Use the old snapshot's effective time. Predict rejection of
a new same-target mention, an intervening finalized reference and
a replacement target. Allow unrelated and future-effective messages.
Two connections, serialized interleaving. Compare watermark only.

803696c. Under seven interleavings, watermark alone accepted both
new same-key collisions. Transactional revalidation rejected those
and the finalized and withdrawn/replaced selection. It accepted the
three unrelated or future-effective writes. This uses caller actor
identity and one frozen effective-time view. It adds a current
ingestion check without altering historical queries.

# 90. Context budget versus candidate indexing
Measure whether a four-candidate window misses a known target after
a long burst of unrelated pending claims. For a valid structured
selector, query matching metadata before applying the context cap.
Keep all collisions visible to the unique test. Predict full recovery
on unique buried targets and zero binds on repeated targets.
Use four deterministic history lengths, two actor names and both
clocks. Exact references and no-budget oracle provide controls.

4fe7f13. Candidate-first filtering and the full-window control each
returned 40 correct references and 16 correct abstentions. A four-row
window over the unfiltered history returned 22 correct and missed 18.
At each nonzero history length it missed six of ten valid references.
This is a recall result. The query may still scan metadata and does
not establish latency or I/O savings.

# 91. Wire candidate filtering into selection and commit
Use the same selector before and after transaction acquisition.
Verify a buried sign-qualified claim can be selected and confirmed,
then replay its revision and exact source spans after reopening.
An intervening collision on the same polarity must veto the commit.
An opposite polarity must leave the sign-qualified selection intact.
Both effective time and ingestion time must preserve earlier states.

91. After twelve distractors the shared selection path confirmed the
older positive claim. A newer negative claim remained pending and
returned a conflict carrying both source offsets and the revision ID.
Both cutoff checks preserved history. A second negative mention
invalidated a negative-only selection before commit. The exact
clarification string and source remained attached after reopen.

Run python verify_selection.py and python -m unittest -q. CPU only.
This round used dedicated selectors and synthetic token targets.
It does not infer selectors from arbitrary prose. No demonstrated
standalone end-to-end conversational gain. Main journal entry point
is unchanged. Caller actor identity, a selected effective time and
SQLite's write lock are assumptions for selection correctness.

NEXT 92. Exercise independently written free-text clarification
dialogues with known gold references. Freeze a parser for modifier and
ordinal scope from dev only, compare narrow grammar and temporal
lexical retrieval on equivalent windows before opening the remaining
LoCoMo slice. Measure false binding, justified abstention, state and
source accuracy separately. Keep the original retrieval scores
frozen and retain the agent gates in MULTISTEP.md.

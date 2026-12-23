# Independent numerical grounding transfer

## 158. FinQA arithmetic evidence diagnostic
Source: https://finqasite.github.io/ and the author repository's
pinned test split, source URL and digest in asset158.json. It uses
expert-annotated numerical programs over financial report tables
and text, a new domain for BranchLedger. This is a retrieval and
typed composition diagnostic, not conversational update or finance
advice. The raw test JSON stays outside Git.

Freeze seed 15841 with the first 16 hash-ranked single-step and
16 multistep cases restricted to add, subtract, multiply, divide.
Program annotations determine cohort membership and supply the
diagnostic executor after retrieval; neither programs nor
answers enter any ranker. Render actual source rows with headers
and paragraph text. Use equal four-document and 320-word budgets
for BM25, pinned CPU MiniLM, and reciprocal rank fusion.
Compare against same-budget annotated source selection. No
recency signal exists in this static-document test. Report
complete annotated source recovery, executable and exact answer
with the supplied operation and argument program, and executions
without complete annotated references. Mere numeric matches can
come from the wrong entity or year. Predict at least half of
the annotated diagnostic will be executable, and at least two
surface-grounded executions across ordinary retrieval selectors
will miss complete annotated evidence. No open-domain program
prediction is scored. Use tolerance 0.00001 for numeric replay.

### Result 158
Frozen eab28b7. Independent FinQA test split 32 disjoint
questions, balanced single and multistep. Program and
annotated same-budget source diagnostics each reproduced
32/32 answer values. Ordinary retrieval complete sources:
BM25 15, dense 22, fusion 21. Surface-grounded exact execution
counts: 16, 24 and 22, respectively. At least one annotated
reference was absent in 1, 2 and 1 executable cases. This
does not prove the alternative source invalid; it shows exact
numeric success is weaker than matching the annotated evidence.
Multistep full coverage was 10/16 for every ordinary method.
Predeclared prediction passes. An untouched sample will
test query-facet coverage against the stronger dense baseline.

## 159. Held-out facet and period coverage
Freeze seed 15929 with 24 single-step and 24 multistep cases
outside 158. Keep four windows and the shared oracle-program
diagnostic. Compare BM25, dense and RRF. New ranker greedily
selects by normalized dense relevance plus .24 weighted
uncovered question keyword coverage, -.12 maximum pairwise
token overlap, and optional .18 uncovered explicit year
coverage. Weights and vocabulary are label blind. Keep the
year-agnostic ablation. Predict at least three more complete
source cases than dense and no decrease in exact program
execution. Track multiple explicit years separately. Use
the native report text and table renderings unchanged.

### Result 159
Frozen 2679046. Full evidence/exact execution on 48 new
cases: BM25 28/29, dense 37/38, RRF 35/36, either facet
variant 37/38. Multistep dense and both variants had 20/24
complete cases. Among 21 queries with two or more explicit
years, both facet variants tied dense at 16 complete cases.
The +3 prediction fails. Uncovered tokens or dates alone
did not improve annotated-source recovery on this sample.
Test an alternative representation that gives row labels
and column roles their own evidence channel while returning
the same underlying source windows.

## 160. Separate schema and cell content
Freeze seed 16033, 24 single-step and 24 multistep questions
disjoint from 158–159. Numeric table cells can dominate a
single text embedding without matching the relevant account.
Using the same dense encoder, compare full source ranking,
schema-only ranking of row labels and unique column names,
and a fixed .70/.30 mix of full and schema similarity.
Paragraph candidates keep their original text. Return unchanged
full documents for all methods at four sources and at most
320 words. BM25 and RRF remain controls. Predict >=2 additional
complete evidence cases over dense and no loss of oracle-program
exact coverage. The separate ranking channel adds CPU embedding
cost, so any equal-score result favors the simpler selector.

### Result 160
Frozen 377d91b. Full source/exact program outputs on 48
fresh cases: BM25 27/31, dense 30/34, RRF 31/34, schema 32/36,
and schema mix 30/34. The predeclared target passes, with
the net +2 entirely on single-step problems. On multistep
cases schema tied dense at 15/24 complete and trailed fusion
at 16/24. Four schema executions lacked full annotations,
the same count as dense. Verify generalization with another
fresh sample and a cheaper schema-only lexical control.

## 161. Stronger schema control and fresh replication
Freeze seed 16143 and a fourth nonoverlapping arithmetic
sample of 32 single-step and 32 multistep questions. The
160 schema treatment, .70/.30 mixture, and raw full-text
controls are unchanged. Add BM25 on the exact same schema
renderings, still returning full evidence windows at the same
four-source budget. Predict at least two additional complete
single-step evidence cases over the strongest control and no
more than one lost multistep evidence case. Use paired
case-level bootstrap for descriptive uncertainty, and track
program execution and annotation completeness separately.

### Result 161
Frozen d923408. On 64 fresh cases, complete annotated
sources / exact oracle-program output: BM25 32/36, dense
38/45, RRF 37/43, schema 36/43, schema mixture 38/45,
schema BM25 34/38. Schema tied dense 17/32 on single steps
and lost two on multistep (19 vs 21). Overall paired schema
minus dense was -3.13 points (95% case-bootstrap interval
-10.94 to +4.69), with seed 16143 and 10,000 resamples.
The single-step advantage in 160 did not replicate against
these controls. Seven dense executions matched the result
without all annotated sources; setting these aside leaves 38
grounded matches by this strict annotation proxy. This does
not disprove alternative valid evidence. Use dense as the
default and keep the cheaper BM25 controls.

## Replay and continuation
Run python -m unittest discover -q and
python verify_funding161.py FINQA_TEST DENSE_DIR. The script
checks pinned hashes in asset120.json and asset158.json and
replays 154–161 serially. FinQA is an independent report
benchmark. The supplied operation program is an oracle for
these results, so there is no end-to-end argument or program
prediction score, time-indexed conversational update score,
or deployment claim.

NEXT 162. On a fresh cohort from the untouched FinQA test
IDs, test query-to-program and operand binding without
showing the labelled program. Start with explicit difference
and sum questions and typed row/column/year bindings. Compare
strict no-answer on ambiguity against a simple heuristic
extractor and the diagnostic supplied-program ceiling.
Freeze routing and thresholds before scoring. Report
full-source and exact-answer accuracy, wrong-period binding,
and false assertions. Extend to independently labelled
conversational totals and ambiguity before treating this as
agent-memory transfer. Use the memory and delay gates in
MULTISTEP.md and the transcripts policy in SCOPE_PROOFS.md.

## 162. Infer operations and bind periods to a single metric
Freeze seed 16223 and up to 48 new hash-selected questions
with explicit two-year sums, differences or directional
changes. Exclude percentage, ratio and average wording.
Only question text routes and labels the operation. From
the same four full evidence windows, parse plain scalar
cells and build period-and-metric coordinates from either
the row or column year labels. No hidden cell outside the
320-word budget is admitted. Compare independent per-period
lexical matching and a strict solver with shared metric,
at least .33 query-anchor overlap and abstention for
different tied values. Compare BM25, CPU dense and fusion
selection, and annotated evidence. Separate diagnostic
supplied-program execution. Predict at least a third
fewer wrong determinate answers under strict binding
vs independent matching at similar supported accuracy
(no loss of more than two correct dense answers).
Correctness and exact annotated source inclusion are
separate; mismatching labels alone is not proven invalid.

### Result 162
Frozen c053bef. Question-only routing yielded 29 new question
IDs. Some IDs share report pages with prior work, so this is
not document-disjoint. Dense independent binding emitted 19
answers, eight correct. Strict shared-metric binding emitted
10, seven correct (wrong determinate reduced 11 to three).
BM25 outcomes were 17/8 and 9/7 emitted/correct; fused
19/8 and 11/7. Diagnostic exact execution with the supplied
program was 22 BM25, 23 dense, 23 fused and all 29
with annotated sources. On annotated retrieval, strict still
answered only seven correctly versus 12 independent. The
dominant remaining limit on exact coverage includes program
and operand parsing. A manual diagnostic exposed missing
percentage-change semantics, unhandled negative parenthetical
cells, a business metric split across fields, and cases where
a question's apparently obvious interpretation differs from
its gold program. Freeze a page-disjoint follow-up before
changing thresholds.

## 163. Signed quantities and percent changes under page holdout
Freeze seed 16343 and at most 48 new cases, excluding every
previous report page and allowing only one question per new
page. Route explicit from/to percentage changes as relative
change against the earlier period. Accept accounting
parentheses or a consistent negative/magnitude mirror in a
single cell. Compare independent matching, shared metric
with unsigned parser, and the same shared matcher with new
cell rules. Both shared variants use .25 overlap on
non-period query anchors. Compare at the same four-window
context against BM25, dense, fusion and annotated evidence.
Predict at least two more correct dense answers from signed
cells over the plain shared ablation and at most one added
wrong answer. Separately track coverage for the new percentage
route and arithmetic program ceiling. Relative percentages
are returned as ratios in both experimental variants.

### Result 163
Frozen 1badd6f. Routing left 44 distinct previously unused
pages, all percentage-change questions. On these pages,
dense independent matching got 20/32 correct/emitted. Plain
shared-metric got 13/19 and signed shared-metric 14/21.
The signed-cell gain was one correct answer and one wrong
answer, failing its +2 prediction. Annotated windows yielded
14/22 signed-shared answers, while a supplied program and
annotated sources reproduced 44/44. BM25 and fusion also
yielded 14 signed-shared correct. Percentage and negative
cell coverage improved modestly. Most remaining losses
under annotated retrieval require better operation or
metric extraction. No held-out absolute-dollar or simple
sum transfer cases remained under this frozen route.

The current combined checkpoint and replay are in EXCEPTIONS.md.
Use additional independent report pages or a separately frozen
dataset to continue end-to-end arithmetic. The percentage test
supports cleaner diagnostic decomposition, with routing,
entity/period alignment and program proof checked separately.

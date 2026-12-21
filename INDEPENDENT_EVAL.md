# Experiment 120 · LongMemEval-S retrieval with matched evidence windows

Parent 962eb35. Use Wu et al., LongMemEval, ICLR 2025. Dataset card
declares MIT. Use the released S cleaned version, rather than the
oracle file that already removes distractor sessions. The raw data and
model files stay outside this repository. Project source
https://github.com/xiaowu0162/longmemeval and data card
https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned.
Download the official files described there.

Freeze protocol before benchmark scoring. Sort instances by SHA-256 of
"branch120:" plus question ID, take first 24 development and next 96
test. No test use for thresholding. Filter sessions strictly later
than the question date, except same minute is eligible. Build 80-word
windows with stride 56, within individual turns. Keep the best BM25
window per session. All retrieval controls consume one representative
window per session and return at most four windows with distinct
sessions. Dense MiniLM measures reranking on a lexical first stage,
with masked mean pooling and cosine. Give lexical and dense methods
the same windows and role-tagged raw content. Compare with recency
and a fixed recency bonus bounded by .15 of maximum BM25.
No "has_answer" or answer_session_ids field used in ranking.
Measure evidence session hit and full recall@4, macro per-question
recall by task, paired bootstrap across questions, seed 120.
Predict dense reranking improves full recall on multi-session cases.
S synthetic history is independent of the authored BranchLedger
fixtures. Evidence coverage is separate from answer accuracy.

54d6322. On 87 answerable held-out questions, complete session
coverage was 58 BM25, 57 temporal BM25, 60 MiniLM reranking and
3 recency. On 20 multi-session questions, 12, 11, 13 and 0.
The direction matched prediction with a small sample. See exact
intervals in long120.json. Nine unanswered cases excluded from
evidence recall and retained for answer scoring. LongMemEval evidence
is session-level here. A selected window can omit the actual answer
even if its session is correct. Frozen raw corpus SHA-256
d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442.

# Experiment 121 · Shared extractive reader

Use a local CPU DistilBERT ONNX extractive question-answering model.
Keep the same four 80-word windows. One span up to 24 model tokens,
ranked by start plus end score less CLS start plus end. Compare
word-normalized exact match and token F1 as transparent proxies,
not LongMemEval's official model-judge score. Select one cutoff from
the prespecified grid on the 24 dev temporal BM25 cases and share it
across retrievers. Record answered-unknown counts and zero-answer
rates. Predict dense gains in evidence do not guarantee a +3 pp
multi-session answer F1 gain. No raw responses in score outputs.

847c430. Shared cutoff 20.0. Dense exact match 17/96 vs
temporal BM25 15/96, token F1 .2164 vs .2025. Multi-session exact
1/20 vs 0/20 and F1 .0917 vs .0417, contradicting the direction of
the preregistered 3-point prediction on this subset. The 5-point
observed difference is small-sample and depends on very few cases.
On knowledge updates, dense 3/12 vs temporal BM25 4/12 despite
complete gold sessions for both at 12/12. Dense answered 3/9
abstention cases incorrectly versus temporal BM25 5/9. Among
answerable cases, none of the methods answered any of 27 temporal
probes exactly. All evidence-coverage flags matched 120 on rerun.
This reader is an extractive DistilBERT model trained on SQuAD.
It is not designed for unrestricted synthesis or calibrated abstention.

# Experiment 122 · Reader failure with gold-marked windows

Diagnostic only. On the same 87 answerable questions, give the
same extractive model four equal-size windows selected from only
gold-marked turns in the gold sessions. Rank windows by raw
lexical match. Keep the shared threshold frozen. Report the
proportion with literal normalized answer available and exact
answer with supplied evidence. Predict updates improve but less
than a quarter of temporal and multi-session answers are exact.
Gold evidence is never used for the real retrievers.

fbeee0b. Gold-marked windows were available on 82/87 answerable
questions. A literal normalized answer appeared in 31/87 windows
sets, only 2/20 multi-session and 3/27 temporal. The shared reader
got 14/87 exact vs dense 11/87, including 4/12 knowledge updates,
1/20 multi-session and 0/27 temporal, consistent with the diagnostic
prediction. This is an oracle retrieval diagnostic with constrained
lexical window selection. It is not the ceiling for a compositional
answer model. Temporal arithmetic, paraphrase and synthesis are
outside the reader's operation.

# Experiment 123 · Fresh comparison with graph-aware lexical retrieval

Keep the same frozen role/date/word-window first stage and four
evidence slots. Use the next 64 hash-selected cases (indices
120–183) that were absent from 120–122. Compare temporal lexical,
dense, reciprocal-rank fusion, lexical bridge and fused bridge.
Graph edges are shared rare non-query words with a penalty for
near-duplicate evidence. Coefficients .15 bridge and .20 duplicate,
reciprocal offset 12, no tuning on this evaluation. Bridge is a cheap
graph-aware lexical control, without gold actor/target IDs, trained
correction parsing or hand-provided edges. Predict graph expansion
improves multihop evidence over fusion alone while recall in
knowledge-update cases stays within two points. Score evidence only.

7d75015. On 63 answerable fresh cases, complete(evidence) counts:
temporal 44, dense 44, fusion 48, lexical bridge 43, fused bridge
47. On 14 multi-session cases: 8, 6, 9, 7 and 8. The proposed
graph gain fails. Fused bridge improved knowledge-update coverage
from 15/16 to 16/16 while losing elsewhere. Prefer direct rank
fusion as a baseline. No head-to-head comparison between the
earlier structured correction graph and these open-language histories
has been made.

## Reproduce

Install requirements.txt plus onnxruntime==1.23.2 and
tokenizers==0.22.1 in a local environment. Obtain assets using
the URLs and hashes in asset120.json. Do not check them into the
repo. The CPU dense baseline uses the MiniLM AVX2 quantized graph.
The extractive reader uses Xenova's DistilBERT SQuAD ONNX export.
Run python verify_independent.py CORPUS DENSE_DIR READER_DIR.
Default checks all five hashes and a frozen 12-case replay across
the four experiments. Append --full for complete recomputation.
Use python -m unittest discover -q for the regression suite.
Metrics use distinct evidence sessions, fixed word windows and
full histories loaded on CPU. No bounded-RAM assertion.

## Decision and next experiment

NEXT 124. Move from single-span reading to a source-constrained
temporal and multi-session reader. Start with an independently
specified typed query subset with absolute-date extraction, dates
from evidence turns, temporal operations and cite-or-abstain.
Train or tune only on the dev partition. Keep other LongMemEval
IDs untouched until the protocol is frozen. Compare BM25, dense and
fusion using the exact same reader. Measure unsupported responses,
official or manually adjudicated answer equivalence, and exact
citation support independently. As diagnostics, give the reader gold
evidence and evaluate whether it can combine facts before blaming
retrieval. The remaining LoCoMo extraction holdout is untouched.
Original BranchLedger answer, multistep and storage gates remain open.

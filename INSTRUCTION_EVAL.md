# Experiment 130. CPU instruction model as evidence selector

Resume d1c0934. Checked the orphaned empty lock and no research
process was active before taking a new lock. Use Qwen2.5-0.5B-Instruct
GGUF Q4_K_M locally with llama-cpp-python, one CPU thread, zero GPU
layers, temperature zero. Freeze prompts and cases before scoring.
Compare same-model direct answer, model-proposed evidence IDs with a
typed executor, an exact symbolic selector and always abstain.
All see four dated records, question and as-of date. Execute status,
day gap and dollar difference with explicit actor, subject, polarity,
unit and time checks. If the model emits no well-formed proposal,
abstain. Compare exact answer, false emissions and proposal coverage.
Do not equate JSON validity with inference validity.
Synthetic records and seeded response vocabulary are deliberately
narrow. Predict fewer unsupported answers with constraints and
at least half of exact answers preserved. Seed 13017; four layouts
of six cases each, supported, late, wrong actor and contradictory.
No deployment. Raw benchmark/user data never sent to a service.

a16ecca, repaired 266d05d. Qwen's Apache-2.0 weights obtained
from https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF and
pinned in asset130.json. CPU wheels .3.18 and .3.2 both depended
on unavailable musl. GCC build of 0.3.16 succeeded after explicitly
overriding missing Clang. The first model run exposed a Python
variable overwritten by the oracle comprehension. Fixed and
discarded the partial run before scoring. All 24 proposed outputs
were JSON objects, but none executed. Direct matched 13/24
including one correct supported answer, two unsupported answers
and two wrong supported answers. Checked tied always-abstain at
14/24, failing the useful coverage prediction. The symbolic
control matched 24/24 given known structured question fields.

# Experiment 131. Matched-context LongMemEval quote proposals

Use the first four answerable and first four abstention update
questions after the published 120/123 split (184 onward), excluding
the date and price routers. No prior answer evaluation on these
IDs. Only 8 cases due CPU cost. Four temporal-BM25 passages and
one model learned on no examples from the new slice. Compare
direct Qwen answers, Qwen quote proposals checked for verbatim
support and the frozen span reader with cutoff 20. Require at least
one correct grounded answer and fewer unsupported responses than
direct. Score normalized exact and token F1, separately count
answering the gold-abstention questions and annotation-session
support. Literal copying is a filter. It cannot establish that an
answer is current, true, or relevant. Store only metadata and scores.

4f01349. The slice had four answerable and only three eligible
abstention cases, seven total. Direct Qwen 0/4 answerable and
one false answer on three abstention questions. Quote prompting
produced four JSON objects, zero valid references, and emitted
nothing. The frozen span reader got 2/4 answerable and answered
two unsupported questions. The useful natural coverage
prediction failed. This tiny update slice is diagnostic and
cannot establish an official LongMemEval score.

# Experiment 132. Remove the operation inference step

Failure in 130 could come from discovering the operation or
selecting references. Test a fresh seed, 13217, with its first
six supported cases. Keep dated records, shared verifier, model
and output limits. Compare the frozen JSON prompt to a short
reference-ID protocol with the expected operation, actor and
keys supplied from synthetic task metadata. Score parseability,
operator match, correct reference count and executable answer
separately. This is a diagnostic with extra structured input
and no unsupported cases. Predict at least two executable
answers once operation discovery is removed.

067e339. JSON baseline produced six decoded objects, two correct
operators, four expected-width reference lists, and zero
executable answers. The reference-only protocol had zero
expected-width outputs and zero executable answers. Supplying
the operator did not solve this model/prompt combination. The
test cannot distinguish wrong underlying references from extra
formatting or an explicit refusal in the short output.

## Reproduce and resume

Qwen model card and license https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF.
Use asset130.json and asset120.json for local asset URLs and hashes.
Install requirements.txt, onnxruntime 1.23.2, tokenizers 0.22.1,
and llama-cpp-python 0.3.16 built against the host libc. On this host
the source build pinned GCC and G++ because Clang was unavailable.
Use the listed CMake flags on supported x86/AVX2 hosts. Run
python verify_instruction.py GGUF CORPUS READER_DIR for pinned assets
and one replay, or add --full to recompute every model call.
Temperature zero and fixed seed do not guarantee bit-for-bit
equivalence across builds. Verify the full regression suite separately.
No source corpus, raw outputs or model weights included. None of the
original deployment gates pass with this model configuration.

NEXT 133. Bypass generative reference formatting. Compare frozen
CPU MiniLM and temporal BM25 for scored candidate pointers, with
deterministic typed selection on top. Benchmark actor collision,
contradiction, as-of time and claim scope as independent constraints.
Prespecify equal candidate/context budget, calibration split and
held-out labels. Report candidate availability, top-choice accuracy,
abstention risk and precision separately. Then use independent
LongMemEval update and multihop IDs for annotated evidence mapping.
Keep the sealed LoCoMo extraction sample. This direction needs proof
on natural data before applying automated memory promotion.

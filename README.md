# Interizon · BranchLedger

**Persistent memory for agents that need to remember what changed.**

BranchLedger is a CPU research prototype for storing claims with their
sources, keeping contradictory evidence, and answering historical
questions. Interizon is the home of the research.

[Quickstart](#quickstart) · [Architecture](#architecture) · [Results](#results) · [Research logs](#research-logs)

## A memory with two clocks

If an agent learns on Friday that a preference actually changed on
Tuesday, it can ask two different questions.

- **Event time** asks what preference was in effect on Wednesday.
- **Ingestion order** asks what the agent knew about Wednesday before Friday’s report arrived.

The journal preserves both views, including the evidence behind each
answer. The same principle supports scoped clarification without erasing
the previous interpretation.

## Architecture

```mermaid
flowchart LR
    A["Text and actor"] --> B["Candidate claims"]
    B --> C["SQLite evidence journal"]
    C --> D["Temporal state and provenance"]
    C -.-> E["Expected-loss policy"]
    E -.-> B
```

| Component | Purpose | Status |
|---|---|---|
| Structured encoder | Bind actor, target, relation and polarity | Working on controlled inputs |
| Episodic journal | Retain claims, revisions, source spans and both clocks | Replayed from SQLite |
| Consolidation | Summarize uniform preferences and preserve exceptions | Tested on a fixed taxonomy |
| Preference extraction | Turn conversational text into candidate claims | Failed the latest recall gate |
| Expected-loss policy | Choose whether to keep, defer, commit or retrieve evidence | Opt-in simulation |

SQLite stores durable evidence. The reference reader rebuilds indexes
in memory on startup. Bounded RAM as history grows is a design goal
that still needs runtime measurement.

## Quickstart

Use Python 3.11 or newer. The basic ledger and decision simulation use
the standard library.

```python
from branch import Ledger

ledger = Ledger("example.sqlite")
try:
    first = ledger.write_memory("ada likes x3", "ada", 10, src="turn-1")
    ledger.write_memory("ada hates x3", "ada", 20, src="turn-2")
    key = ("pref", "ada", "x3")
    assert ledger.query_memory(key, t=15)[0] == 1          # positive
    assert ledger.query_memory(key, t=25)[0] == 2          # negative
    assert ledger.query_memory(key, t=25, known=first)[0] == 1
finally:
    ledger.db.close()
```

Use a fresh database for independent runs.

```bash
python decision97.py
python -m pip install -r requirements.txt
python -m unittest discover -q
```

## The decision equation

For a proposed update, choose the action with the lowest expected loss.
A read has value when it is likely to change the terminal decision enough
to justify its cost. [Experiment 97](DECISION.md) compares the policy
with a fixed threshold, a no-read policy, and always reading. It uses
synthetic candidate probabilities and a signal with known reliability.

## Results

| Evaluation | Observed result |
|---|---|
| Temporal replay | 3,200 of 3,200 oracle matches after reopen |
| Matched temporal retrieval | Indexed state and temporal BM25 both 256 of 256 |
| LoCoMo evidence at five turns | Context 600 of 1,145, BM25 440, dense LSA 317 |
| LoCoMo multi-session evidence | Context 20 of 250 |
| Fresh conversational extraction | Prototype recovered 0 of 7 annotated preferences |
| Selective evidence reads | 20.2% lower simulated loss than no read with matched calibration, and more wrong writes. Loss increased under drift |

LoCoMo scores measure evidence coverage. Independent answer accuracy,
abstention, pretrained dense retrieval and the full storage advantage
remain open. See [the full audit](FULL_TEST.md) for protocols and
limitations. The original corpus must be obtained separately as
described in [the conversation study](CONVERSATION.md).

## Research logs
See [grounding claims in replies](GROUNDING.md) for held-out simulated and human dialogue tests, a failed transfer, how often callers accept a wrong read-back, and why a yes is not a second witness.

See [what kills a memory](DECAY.md) for an engine trained on checkable code facts that judges prose on unseen projects, and why its lead over a simple rule is not established.

See [memories testify about each other](TESTIMONY.md) for 8,888 executable memories checked across real library upgrades: dependency alarms were 96% false, ordering rechecks by risk helped, and shared testimony did not.

See [a multi-tier code memory over a whole library life](LIFETIME.md): on 15 unseen libraries it avoided about 65% of stale answers for two rechecks in twenty, without a language model.

See [a project too long for a summary](LONG.md): with fresh agents our memory kept 48 of 48 facts, a summary 33, searching the raw log 47.

See [all parts together](MEMORY.md): one command that gives a fresh agent the handover and the code its task needs, and what is not shown yet.

See [the gate in front of the tiers](GATE.md): safety, proof and worth checks on every update, and why the first small learned judge is switched off.
See [local instruction-model tests](INSTRUCTION_EVAL.md) for typed proposals, evidence checks and natural update failures.
See [typed temporal and arithmetic reading](TEMPORAL_READER.md) for the source-cited results and coverage limits.
See [independent LongMemEval results](INDEPENDENT_EVAL.md) for a pretrained CPU control and the remaining answer-level gap.
See [answer-level evaluation](ANSWER_EVAL.md) for temporal and role contrasts, bounded transfer chains and the latest corpus audit.
See [durable journal experiments](JOURNAL_POLICY.md) for replay, retrieval controls, and CPU storage and latency results.
The [decision-policy follow-up](ROBUST_DECISION.md) tests equal false-write limits, calibration drift and withheld decisions.

| Area | Where to start |
|---|---|
| Decision policy and next experiment | [DECISION.md](DECISION.md) |
| Verification and research gates | [FULL_TEST.md](FULL_TEST.md) · [MULTISTEP.md](MULTISTEP.md) |
| Language, quotations and scope | [PREFERENCE.md](PREFERENCE.md) · [SCOPE.md](SCOPE.md) · [RELATION.md](RELATION.md) |
| Conflict resolution and recovery | [CONFLICT.md](CONFLICT.md) · [CLARIFY.md](CLARIFY.md) · [SELECT.md](SELECT.md) |
| Delayed effects, drift and scale | [TIMING.md](TIMING.md) · [DELAYS.md](DELAYS.md) · [SCALE.md](SCALE.md) |

The GitHub export includes a [Git bundle](history/BranchLedger.bundle)
with the original local commits. To recover that history locally, download
the bundle file and run `git clone BranchLedger.bundle BranchLedger`.

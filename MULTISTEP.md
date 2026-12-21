# Planning with delayed effects

## Repeat the experiment

    python multistep.py > multistep.jsonl
    python multi_follow.py > multi_follow.jsonl
    python multi_stress.py > multi_stress.jsonl
    python multi_report.py multi_follow.jsonl
    python -m unittest -q

Report columns are world, method, goals, solved, plans attempted, shortest
successful plans, exact eight-step endpoints, and model selection counts.
The entries field counts dictionary keys and cannot be used to compare bytes.
Scikit-learn may warn about many unique classes in a small sample. Each
class is a discrete change pattern, so classification is intentional.

Each world has a visible six-bit state and seven actions. Six control a
random permutation of bits, and one is a no-op. A single random walk of
160 transitions per world supplies training evidence. Effects occur now
or one step later. In coupled worlds a neighboring bit determines whether
a second bit also toggles. Interaction and triple worlds use the parity
of two or three other bits to control this secondary toggle.

Each model learns an XOR change mask from observations. The original selector
chooses among conditioning keys for current action, previous action, the pair,
state with previous action, or full state and both actions. Follow-up models
include a depth-two decision tree per previous action, a current-action tree,
and a previous-action rule learner. The latter searches all 22 subsets of
zero, one or two state bits. For each action minimize training misclassifications
plus 0.5 times (2^subset_size − 1). An unobserved bin uses the action mode.
Adaptive selection minimizes errors on the last 40 transitions after fitting
on the first 120, then refits on all 160. The pilot selector additionally
breaks ties by dictionary size. Bit-mask search is O(n d²) for n transitions
and d state bits before tabulation. Precomputing all states costs O(2^d)
per action, so this implementation is limited to small worlds.

Planning uses breadth-first search over (state, previous action), at most
448 nodes and seven actions per node, depth capped at nine. For each of eight
starts per seed, the evaluator samples eight goals whose true shortest path
is at least three moves. Starts reset pending effects to no-op. No goals or
oracle paths enter training. State values can recur between training and
evaluation. Execute once without corrections and score the terminal state,
not any pending effect after termination. No plan counts as failure.
Also test 100 independent random eight-action sequences per seed.

## Outcomes

The pilot (1101–1120) solved 159/1280 coupled goals using the original
selector. On fresh seeds 1401–1420 and then stress seeds 1701–1720,
each row below contains 1280 goals and 2000 random sequence endpoints.

| World | Original selector solved | Lagged tree solved | Adaptive solved | Adaptive endpoints |
|---|---:|---:|---:|---:|
| Instant | 1280 | 19 | 1280 | 2000 |
| Delayed | 1280 | 1280 | 1280 | 2000 |
| Coupled | 173 | 1280 | 1280 | 2000 |
| Two-feature | 195 | 576 | 1264 | 1917 |
| Three-feature stress | 196 | 207 | 186 | 191 |

Different goal instances within each seed share a world. The counts are
descriptive, not independent trials. The two-feature family favors the rule
learner. Its advantage collapses on a three-feature dependency. These are
deterministic synthetic simulators with retraining per world, not evidence
of broad transfer or a complete memory system.

## Next experiment and research gates

Test adaptive feature order penalized by held-out error against equally
expressive decision trees and direct lookup. Include independent higher-order
and non-parity transitions, observation noise, variable delays and matched
training budgets. Do not tune on the stress set. Preserve the pilot results.
Keep a running log with the newest verified commit and next experiment.

The research goal is reliable long-horizon agent memory. Treat the original
targets as provisional gates: exact historical replay, no unsupported universal
claims on the controlled suite, and reproducible retained performance on
independent conversations. With matched readers and budgets, seek at least
+5 percentage points in update accuracy and +3 in multihop F1 against the
strongest control, at most 2 points lost in single-hop F1, no increased
unsupported answers and at least 30% storage savings on compressible workloads
including metadata. Compare dense retrieval, temporal BM25 and indexed
structured storage. Report uncertainty, latency and negative results. A goal
is not established until independent replications and an integrated test
cover role binding, updates, abstraction, contradictions and abstention.

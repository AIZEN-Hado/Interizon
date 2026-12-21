# Prediction under a fixed probe budget

## Scope and protocol

These are simulation results with no language parser or external actions.
The learner starts with an empty bank and knows the eight available actions and
four outcomes. Twelve hidden response tables recur once in random order in
each of eight rounds. A fresh independent result for every action is predicted
after 4 or 10 probes of the current episode, including actions already probed.
This differs from the previous held-out-action benchmark. No actions are
excluded. Test results never enter memory or affect the next probe. A given
seed assigns all methods identical latent tables, episode order, outcomes
per action and repeat number, and independent test observations. Each run
scores 96 × 8 = 768 predictions. All probes cost one. CPU time is excluded.

- Stable flips each observation independently to a different result with
  probability 0.08.
- Drift changes four responses in six of the twelve tables after 48 episodes.
  The agent receives no change notification. These altered tables count as
  new classes for the evaluator only.
- Noise sets the first two actions to uniform outcomes from the start. The
  other six retain the 8% error rate. Those two signals are unpredictable
  even for an agent with the source tables.

## Decision rules

Let w be the current prototype probabilities including a new slot, q the
predictive distribution, n the episode action count and N the archive count.
The three-term rule adds information gain in bits about the prototype to

    (0.25 + 0.65 w_new) (1 + 0.6 / sqrt(1 + N)) / (1 + n)
    + 0.65 E / (1 + n).

After observing y, the action-specific error tracker becomes
0.8 E + 0.2 max(0, 2 (sum(q²) − q[y])). The coefficients are heuristic.
The ablations omit one term apiece. Gain alone retains the previous local
exploration bonus 0.35 / (1 + n). Balanced selects uniformly among the
least-sampled actions in the current episode.

Every eight episodes, revision-enabled policies reconsider the last sixteen
assignments once. Remove the episode counts, compare integrated evidence
with each existing class and a new slot, and move only for a strict improvement.
Empty slots keep stable IDs but have zero predictive weight. A journal retains
each original assignment and every move. Explorer.snapshot(t) reconstructs
the labels after episode t, including revision at that boundary. Explorer.save
and Explorer.replay persist this history, error state and random generator
between episodes. Historical predictions are never rescored after revision.
Reassignment can improve training evidence while damaging future accuracy.

The follow-up maximizes expected accuracy after exactly one additional probe:

    V(a) = (1/A) sum_y sum_b max_z P(probe a gives y, future b gives z | history).

The joint probability averages over learned prototypes. When b = a, both
draws share a Dirichlet-distributed response vector. The code includes the
second-moment correction and tests against explicit posterior updates.
This is a one-step decision, not planning a multistep sequence. With K
stored slots, A actions and Y outcomes, the joint costs O(K A² Y²) time
and O(A² Y² + K A Y) space. Ordinary scoring is O(K A Y). A revision pass
over W episodes costs O(W K A Y). Storage adds one count matrix per episode
and a constant-size record per edit.

## Reproduction

Use requirements.txt with Python 3.12. Run from the repository root.

    python -m unittest -q
    OPENBLAS_NUM_THREADS=1 python explore_bench.py > exploration.jsonl
    OPENBLAS_NUM_THREADS=1 python forecast_followup.py > forecast.jsonl
    python explore_report.py

The primary sweep has 10 seeds (721–730), 3 environments, 2 budgets and
8 configurations. The follow-up uses 10 new seeds (831–840), 3 environments,
2 budgets and 2 policies. Compare only within each sweep. The plus sign
in report output indicates revision. ARI is adjusted Rand index of final
assignments, bits is mean negative log probability of the actual outcome,
and late is prediction accuracy on the final 48 episodes. Confidence
intervals resample paired seed differences 10,000 times. They are exploratory,
with only ten seeds and no correction for multiple comparisons.

## Independent follow-up

Mean accuracy across all rounds. Differences and 95% intervals are in
percentage points. The drift row includes both halves of each run.

| Environment | Budget | Balanced | One-step value | Difference (interval) |
|---|---:|---:|---:|---:|
| Stable | 4 | 64.95% | 65.92% | +0.98 (−1.47, 3.71) |
| Drift | 4 | 62.63% | 63.71% | +1.08 (−0.77, 2.97) |
| Noise | 4 | 53.89% | 53.91% | +0.01 (−1.69, 1.68) |
| Stable | 10 | 84.56% | 87.38% | +2.83 (1.52, 4.11) |
| Drift | 10 | 83.58% | 87.19% | +3.61 (2.45, 4.79) |
| Noise | 10 | 71.52% | 72.32% | +0.79 (−0.55, 2.14) |

For the second half of drift runs at budget 10, value obtained 86.90%
versus 82.63% balanced. Neither follow-up policy uses revision. Comparing
the result against a revision-enabled policy needs a new paired experiment.

## Primary sweep

Percent correct on independent draws. Each cell aggregates 7,680 predictions.

| Environment | Budget | Balanced | Balanced + revision | Gain | Three terms | Three terms + revision |
|---|---:|---:|---:|---:|---:|---:|
| Stable | 4 | 62.64 | 63.74 | 53.95 | 57.79 | 58.36 |
| Drift | 4 | 61.37 | 61.32 | 54.58 | 57.12 | 57.24 |
| Noise | 4 | 52.07 | 53.05 | 46.86 | 46.71 | 46.64 |
| Stable | 10 | 81.86 | 83.79 | 84.79 | 84.43 | 86.89 |
| Drift | 10 | 83.09 | 84.34 | 85.49 | 85.42 | 87.11 |
| Noise | 10 | 69.62 | 70.17 | 71.39 | 71.12 | 71.45 |

At ten probes, revising the three-term assignments improved accuracy by
2.46 points in stable environments (95% interval 1.24 to 3.70) and 1.69
points under drift (0.65 to 2.85). Noise was inconclusive (−0.33 to 1.02).
The full score did not reliably beat the simpler gain rule at this budget.
Dropping novelty reduced stable ten-probe accuracy from 84.43 to 51.48%
and reduced mean distinct actions sampled from 8.00 to 3.02. Dropping error
gave 85.33% in that cell, so the error bonus has no clear justification there.

Recommendation: retain balanced exploration at low budgets. Test the simpler
gain and one-step value policies with and without revision on matched seeds
before adopting a default. These resettable simulations do not validate
multistep planning, natural-language memory or real-world causal reasoning.

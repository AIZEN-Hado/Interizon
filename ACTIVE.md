# Choosing experiments for an unknown expression

This CPU simulation tests a closed set of hypotheses. It does not learn the
hypothesis space, the outcome model or a natural-language parser. No external
action is taken. The simulator supplies the likelihood model to all policies.
The alias observations used in SEMANTICS.md are a different experiment.

## Model and protocol

Use the earlier 24 possible meanings (topic, sensor, sign, argument order)
and two possible primary sensor orientations. Start with a uniform joint
posterior. A probe sets a topic and argument order. Matching settings yield
a signed sensor response. Other settings yield null. Each reader returns the
expected result with probability .94, otherwise each of six alternatives has
probability .01. Actions 0–3 use the primary reader at cost one. Actions 4–7
use the reference at cost two. Setting is twice the topic plus order. Result
zero is null. Other results equal 1 + 2 times sensor + positive sign bit.

Update the 48 weights by multiplying by the selected outcome likelihood and
normalizing. For each affordable action calculate H(Y) minus the posterior
average of H(Y given meaning), marginalizing orientation inside each meaning.
Choose the largest ratio of this quantity to action cost. This greedy objective
can spend the budget poorly near the last step. One decision uses O(A M S Y)
time for actions, meanings, orientations and outcomes. Belief storage is O(M S).
The likelihood table is shared. Probe costs are hypothetical, excluding CPU.

Random samples affordable settings and readers uniformly. Fixed sweeps four
primary settings then cycles reference settings while affordable. Target sweeps
the primary reader then checks the current best hypothesis with the reference.
Reserve also spends the last two units on a reference check even when the
sweep is incomplete. This last comparator was added after inspecting results.
All policies use the same posterior and cost limit. Ties pick the first index.

## Results

Pilot seeds 3101–3110, 240 balanced trials per seed per condition, budget 10.
Every policy sees the same potential draws per trial, step and action.
Accuracy is forced choice. A separate proposal requires posterior at least .99.

| Condition | Random % | Fixed % | Target % | Gain % | Gain wrong / proposed |
|---|---:|---:|---:|---:|---:|
| Stable | 69.67 | 82.04 | 98.79 | 99.08 | 1 / 2244 |
| Primary reversed | 69.67 | 82.04 | 98.79 | 99.08 | 1 / 2243 |
| Primary reversed on steps 2–5, zero based | 69.46 | 82.04 | 98.79 | 98.96 | 1 / 2237 |
| Both reversed | 16.00 | 13.00 | 0.54 | 0.50 | 2239 / 2239 |
| Primary reversed, no reference | 46.50 | 49.17 | 49.96 | 50.00 | no proposals |

The policy assumes a constant primary orientation and trusted reference.
A shared flip is indistinguishable from a meaning with opposite sign.
With only the primary, ambiguity remains and forced choices break ties.

Follow-up seeds 4301–4320, 4,800 trials per policy per budget, stable readers.
Paired bootstrap over seeds, 10,000 resamples, exploratory 95% intervals in
percentage points for gain minus reserve. No multiple-comparison correction.

| Budget | Gain % | Target % | Reserve % | Difference interval |
|---|---:|---:|---:|---:|
| 4 | 67.08 | 43.15 | 70.50 | −4.25 to −2.63 |
| 6 | 91.27 | 88.71 | 88.71 | +1.85 to +3.25 |
| 8 | 97.81 | 96.67 | 96.67 | +0.50 to +1.83 |
| 10 | 99.10 | 98.83 | 98.83 | −0.13 to +0.67 |
| 12 | 99.75 | 99.60 | 99.60 | −0.06 to +0.36 |

## Reproduction

    python -m unittest -q
    python active.py > active.jsonl
    python report_active.py active.jsonl
    python budget_active.py > budget_active.jsonl
    python -c 'from budget_active import *; summary(list(map(json.loads,open("budget_active.jsonl"))),"reserve")'

The JSON lines store aggregate trial counts. The separate Session class in
active_session.py persists individual action and outcome pairs when used.
Open Session(path, key), call propose(), then record(action, result) with
a simulated observation. Reopening the same key replays the evidence with
the original budget and reader setting. Keep the same model version.
The sidecar never writes inferred facts to the ledger. suggestion(shared_risk)
mixes each sign with its opposite under a stipulated shared flip probability.
A 2% risk caps confidence at 98% and therefore blocks all 99% proposals.
This is sensitivity analysis, not an estimator or a fault detector.

Next test a learned likelihood on unseen transition rules, compare finite
horizon decisions with the reserve baseline, and measure dependence between
readers before treating any source as independent.

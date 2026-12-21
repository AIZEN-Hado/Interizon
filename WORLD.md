# Learning an unknown number of action-response patterns

The previous simulator handed the learner 24 candidate meanings and the true
likelihood table. This experiment starts with no prototypes and learns one
categorical distribution per action per discovered prototype. It assumes a
known action and output alphabet. It learns responses to resettable probes,
not a full multistep environment, a free-form language model or causal structure
among arbitrary sensors. This module is experimental and separate from the
authoritative preference ledger.

## Mechanism

For each new unnamed episode, count observed action/outcome pairs in X.
A prototype C stores counts from past episodes assigned to it. For Y outcomes
and a symmetric Dirichlet prior with alpha = 0.25, compute

    L(C) = sum over actions a of
      log Gamma(Y alpha) - log Gamma(Y alpha + sum_y C[a,y])
      + sum_y (log Gamma(alpha+C[a,y]) - log Gamma(alpha))

Each existing prototype receives log weight L(C+X)-L(C)-L(X).
An extra candidate for an unseen behavior receives zero. Normalize all weights
by softmax. A contribution to L is the integrated probability of an ordered
outcome sequence conditional on the selected probes. The prior gives each
existing prototype and the new slot equal weight. There is no supplied count
or maximum number of concepts. The predictive probability of outcome y
given action a for candidate C is (C[a,y]+X[a,y]+alpha) divided by
the sum of this numerator over y. Use C=0 for the new slot.

The gain policy maximizes entropy of the mixture minus mean component entropy
in bits, plus 0.35/(1+episode probes of this action). The entropy difference
rewards discrimination among prototypes. The extra term encourages exploration.
The coverage variant adds 0.60/sqrt(1+historical probes of this action).
Balanced picks uniformly among the least sampled available actions.
After 12 probes, commit to the highest weight, creating a prototype only when
the new slot wins. Ties favor the earliest prototype. A wrong assignment can
persist because this implementation does not revisit past assignments.

With K prototypes, A actions and Y outcomes, each decision takes O(KAY)
time and working storage. The archive also retains O(episodes x A x Y)
counts for replay. World.save and World.replay use a trusted local NPZ with
committed counts, decisions, policy and random generator state. Resume between
episodes with the same code version. An unfinished episode is caller-owned.

## Protocol

Each hidden behavior is a random table for eight actions and four outcomes.
Each episode resets to one hidden behavior. Half the behaviors initially recur
four times each, then all recur five times each in shuffled order. Outcomes
flip to a different output with probability 8% (30% in the noisy case).
In the near case each pair of tables differs on just one action.
No labels or table values are passed to the model. The evaluator generates
matched noisy potential outcomes by episode, action and repeat number, plus
independent test outcomes. The learner sees only selected results.

The pilot allows at most six distinct probes, chosen by the agent.
The matched follow-up randomly hides two actions before each episode for
both policies. This breaks the feedback loop that can leave the same actions
unobserved forever. Prediction accuracy is for independently sampled outcomes
on those two settings, including noise. The nearest baseline copies the previous
episode with highest modal agreement count divided by one plus the number
of overlapping observed actions. Global pools counts without grouping.
Hard uses the winning prototype, mixture averages over the precommit weights.
For a tie on a predicted outcome, every model uses the first index.
ARI is adjusted Rand index against hidden classes across the entire stream.
Novelty precision and recall count a correct birth only on the first appearance
of a hidden class. This is distinct from correct classification later in time.

## Reproduction

Use the pinned dependencies. Run from the repository root.

    python -m unittest -q
    python world_bench.py > world.jsonl
    python matched.py > matched.jsonl
    python coverage_run.py > coverage_run.jsonl
    python world_report.py world.jsonl
    python world_report.py matched.jsonl
    python world_report.py coverage_run.jsonl
    python world_compare.py

The two 180-run experiments use seeds 61–70 and 161–170 respectively.
Each crosses three environments, three class counts (6, 18, 36) and two
policies. The coverage comparison uses seeds 261–270 and 18 classes only.
The seed is the resampling unit. Prediction rates and novelty statistics pool
counts across sizes. ARI averages runs equally.

## Measured results

In the pilot, gain in normal conditions achieved ARI 0.899 but only 22.42%
prediction accuracy on omitted actions, identical to global and nearest.
After the first episode, previously seen actions discriminate candidates
while never-seen actions predict the same uniform distribution for every
candidate. The policy kept skipping the same two. The follow-up coverage
bonus raised accuracy from 22.74% to 54.64% on separate 18-class streams,
still behind balanced sampling at 72.74%. Each policy in this comparison
selected its own omitted actions, so these tasks differ.

Matched prediction accuracy, 8,400 held-out outcomes per policy per condition

| Environment | Balanced mixture | Gain mixture | Nearest on gain probes | Gain minus balanced, 95% interval in points |
|---|---:|---:|---:|---:|
| Normal | 69.51% | 72.80% | 52.74% | +2.07 to +4.45 |
| Near | 76.18% | 77.42% | 50.23% | +0.37 to +2.14 |
| Noisy | 39.21% | 39.81% | 31.74% | −0.60 to +1.85 |

Intervals are exploratory paired bootstraps across 10 seeds with 10,000 draws.
No multiplicity adjustment. Normal gain recognized 76% of first appearances
with 80.28% precision. In the near setting recall dropped to 53.17% because
distinct classes often look alike. Prediction can still be good when seven of
eight responses are shared. In noise, precision was 45.59% and recall 50%.
The model cannot be trusted to create permanent semantic records automatically.

| Hidden count | Normal mean inferred | Near | Noisy |
|---|---:|---:|---:|
| 6 | 6.1 | 4.1 | 9.2 |
| 18 | 17.5 | 11.6 | 21.4 |
| 36 | 33.2 | 20.8 | 35.2 |

The matched experiment demonstrates conditional transfer with randomized
coverage. It does not cure self-directed exploration. The next test should
reserve a random subset for exploration before optimizing discrimination
and score all actions on an independent future episode. Keep uncertain
assignments reversible and compare against simple balanced sampling.

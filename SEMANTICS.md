# Can the ledger learn which expressions are interchangeable?

**Decision.** Keep learned aliases outside authoritative state. In the simulator
the sign of an observed change is useful, but simple histogram overlap beats
the proposed weighting. In independent text retrieval the learned expansion
does not beat character BM25. No component in this experiment writes facts
to the production path. The simulator and the text experiment answer separate
questions. The text dataset has no before/after state measurements.

## Reproduction

Use Python 3.12 with requirements.txt. The synthetic tests work offline.

    python -m unittest -v
    python effect_bench.py
    python calibration.py
    python bracket_bench.py
    python compare_effects.py
    python get_banking.py ../banking_data
    python language.py ../banking_data
    python routing.py ../banking_data

Each benchmark prints the JSON or JSON lines preserved in this repository.
The public data is external. The downloader verifies Git blob identities,
and the same check runs before scoring. The evaluated CSV files were retrieved
through GitHub's file API. Local verification was tested on those files. If the
download URL changes, put the original train.csv and test.csv in the indicated
folder, preserving CRLF line endings.

## Experiment 1. Grounding an opaque expression

The task matches a query expression to one of 24 reference expressions.
Each randomly named expression describes one combination of two topics,
three channels, two directions and two argument orders. No surface spelling
or gold mapping goes into the encoder. Two delimited arguments, coarse
argument types, context codes and comparable sensors are supplied. This is
grounding from repeated observations, not zero-shot understanding of new prose.
The complete set of references makes the task easier than open-world inference.

For every phrase p and view v accumulate counts n(p,v,j). The coordinates are
context, ordered entity-type pairs, unsigned changed field, or (field, sign).
Use only one of the two field representations per comparison. Define
f(p,v,j) = sqrt(n(p,v,j) / (3 + sum_j n(p,v,j))).
Score an alias by summing products of matching coordinates over included views.
This is a support-weighted histogram affinity. It is not evidence for a new
mathematical similarity family. Empty views contribute zero. Per event the
online update costs O(number of observed fields + text length). With P phrases
and D total feature coordinates, the evaluation creates O(PD) dense entries
and scores Q queries against R references in O(QRD) time.

Each seed has 24 reference expressions with 48 exposures each. The 36 query
expressions cover all meanings plus 12 random repeats of meanings under new
names. Thirty seeds per condition. Each episode perturbs context with
probability .18, swaps roles with probability .15, redraws the changed field
with probability .16, and reverses its direction with probability .15.
Independently hide outcomes with probability .30, .85 or 1 for queries and
.30 for references. In the inversion stress test only query signs reverse.

At 12 query exposures on seeds 101–130, 1,080 decisions per condition

| Visibility | Context + roles | Add unsigned field | Add signed field instead | Opposite matches with sign |
|---|---:|---:|---:|---:|
| 70% | 148 | 486 | 1005 | 35 |
| 15% | 148 | 403 | 726 | 149 |
| 0% | 148 | 148 | 148 | 158 |
| 70%, reversed | 148 | 486 | 27 | 991 |

Counts report exact matches except the last column. Forced-choice ties go to
the first reference in the shuffled order. Unsigned evidence cannot identify
the sign by construction. Correct under inversion would require an external
orientation cue. A margin above .18 accepted 388 correct out of 388 under
standard conditions, but 0 correct out of 384 when reversed. See effects.jsonl
for exposure sweeps, swaps and ablations. These are clustered observations.

### Simpler controls

On separate seeds 1201–1230, 12 exposures each, using identical signed evidence

| Condition | Profile | Normalized histogram intersection | Categorical naive Bayes |
|---|---:|---:|---:|
| Standard | 1004 | 1026 | 1026 |
| Sparse | 719 | 736 | 648 |
| Inverted | 24 | 18 | 26 |

Each row contains 1,080 queries. Prefer histogram intersection as a reference
for further trials. Its scores need their own abstention calibration. No
superiority claim follows from these simulations.

### Calibration failure

In calibration.py, each sensor gets nine external moves with known direction.
Keep channels with at least eight agreeing votes. The proposal gate requires
four signed observations and a score gap over .18. Seeds 401–430 showed that
stale probes admitted 341 errors among 342 accepted aliases. In bracket_bench.py
we add a second probe window and keep channels only if both agree. Results
below use new seeds 901–930 with 1,080 queries per row. Standard probes have
5% error and noisy probes 25%. These are extra observations with a real cost.

| Condition | One window, wrong / accepted | Two windows, wrong / accepted |
|---|---:|---:|
| Stable | 2 / 372 | 2 / 352 |
| Consistent reversal | 2 / 372 | 2 / 352 |
| Noisy probes | 2 / 156 | 1 / 64 |
| Reversal after first probe | 366 / 367 | abstained on all |
| Reversed only between probes | 366 / 367 | 347 / 348 |

The orientation of the observed effect is the product of the latent action sign
and sensor sign. Simultaneously reversing both leaves the measurements identical.
More observations of the same type cannot solve that ambiguity. Future tests
should compare an independent contemporaneous witness and a veto on disagreement.
Do not use the alias score to apply an automatic override.

## Experiment 2. Independently authored language

[PolyAI BANKING77](https://github.com/PolyAI-LDN/task-specific-datasets/tree/master/banking_data),
© PolyAI Limited, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Casanueva, Temčinas, Gerz, Henderson and Vulić (2020),
[Efficient Intent Detection with Dual Sentence Encoders](https://arxiv.org/abs/2003.04807).
Data are tokenized and vectorized locally. Only aggregate scores and confusion
labels are included. No raw dataset is redistributed.

### Retrieval with labels hidden during ranking

Use 10,003 training utterances as witnesses and 3,080 official test queries.
The task is to retrieve a witness sharing the query's intent. Multiple witnesses
may qualify. Top five is a hit when any one of five has the correct intent.
Training order is shuffled once with seed 71. Each word accumulates contexts
across utterances or in ordered offsets up to two places away. Use overlap
of square-root normalized profiles weighted against frequent contexts.
Add up to three mutually selected neighbors per query word weighted by
squared affinity. Query tokens are binary. BM25 uses k1=1.2 and b=.75.
Character BM25 uses within-word 3–4 grams. Validation of duplicate sensitivity
excludes 32 test items whose normalized tokens already occur in training.

| Method | Top 1 / 3080 | Top 5 / 3080 | Top 1 on 3048 fresh |
|---|---:|---:|---:|
| Word BM25 | 2473 | 2890 | 2443 |
| Context expansion | 2448 | 2881 | 2418 |
| Offset expansion | 2483 | 2894 | 2453 |
| Combined expansion | 2472 | 2895 | 2442 |
| Character BM25 | 2566 | 2916 | 2536 |

Paired bootstrap over 77 intent groups, 10,000 samples. The combined gain
against word BM25 has a 95% percentile interval of −0.81 to +0.65 percentage
points. Character BM25 gained 3.02 points, interval +1.49 to +4.64.
These exploratory intervals do not adjust for multiple comparisons.

### Follow-up supervised classification

Use 8,002 training rows and 2,001 stratified validation rows. Intent IDs are
supervision and should not be interpreted as physical consequences. Word and
character TF-IDF features are shared across classifiers. From each normalized
intent profile subtract its four nearest rivals' pooled profile in square-root
coordinates. Add the resulting normalized residual score to the centroid score.
Select a separate margin cutoff for each model at validation's 75th percentile.

| Method | Top 1 / 3080 | Wrong / accepted |
|---|---:|---:|
| Centroid | 2533 | 2 / 878 |
| Residual | 2433 | 11 / 876 |
| Combined | 2611 | 4 / 859 |
| Linear SVM | 2805 | 2 / 859 |

The custom combination beats the centroid but loses to the linear SVM. The
classification task is separate from unlabeled retrieval. This is follow-up
analysis on the same test set, not an independent replication. No pretrained
dense model, conversation benchmark or human preference trace was evaluated.

# Experiment 97 · Expected loss and evidence retrieval

Freeze policy and simulator at parent 7a63077. Each trial receives
one probability that a candidate is a genuine update. Outcomes are
sampled from that probability, with four independent RNG seeds and
2,048 trials per seed. All methods share each draw. Each may observe
the same simulated evidence signal once. Selective retrieval occurs
only if expected terminal loss falls enough to pay for the read.
Costs are 12 for a wrong write, 5 for omitting a real update, 1 for
deferral and 0.4 for a read. The decision model assumes signal
sensitivity .95 and false-positive rate .05. Under shift, actual
values become .65 and .30 while the policy stays frozen.

Predict selective retrieval beats the fixed threshold and no-read
policy under matched calibration. It should read fewer times than
always-read. Report all costs, wrong writes and missed updates.
Do not treat simulated calibrated probabilities as real parser output.
The units and probabilities are research assumptions.

## Results

| Signal | Policy | Reads | Correct writes | Wrong writes | Loss per case |
|---|---|---:|---:|---:|---:|
| Matched | Fixed threshold | 0 | 1,108 | 32 | 0.782227 |
| Matched | No read | 0 | 1,108 | 32 | 0.755127 |
| Matched | Always read | 8,192 | 3,317 | 56 | 0.673438 |
| Matched | Selective | 5,824 | 3,377 | 85 | 0.602368 |
| Shifted | No read | 0 | 1,108 | 32 | 0.755127 |
| Shifted | Selective | 5,824 | 2,639 | 367 | 1.442700 |

At matched calibration, selective retrieval cut expected-cost
simulation loss by 20.2% versus no read, with 53 additional false
writes. Under the fixed harm constraint of no increase in unsupported
writes, this experiment fails. It also fails robustness to drift.
Dense retrieval and actual disk latency are outside this simulation.
The real journal does not invoke this policy automatically.

Next, test a conservative policy over several plausible evidence
reliabilities and compare policies at the same false-write budget.
Keep score calibration, cost estimation and evaluation samples
separate. Measure coverage loss and real read costs.

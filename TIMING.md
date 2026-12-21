# Timing uncertainty

26. At bd8e195 test whether the earlier recency benefit holds with
unannounced changes, 20% observation corruption and 20% per-event lag
jitter. Compare full, last 40, exponential decay (half-life 20), and a
single estimated change point (minimum 20 observations each side, stride
4, penalty 12 mismatches). Predict decay beats full by five points after
repeated changes. Test both the step-12 endpoint and after three idle
ticks. Known-base control knows the true final nominal lags but not
individual random variations. 60 seeds, 64 test walks per world.

Run python jitter.py > jitter.jsonl. The single split improved single-shift
results from 1805 to 2746 of 3840 but worsened repeated-shift performance
from 2122 to 1646. Decay reached 2173 on repeated shifts, only +1.33
points. Reject the five-point prediction. All full-history assignments
recovered all action owners and settled correctly; parity of all issued
toggles is independent of timing once they arrive. These are endpoint
forecasts, not goal completion or general planning.
27. Estimate owner using the full trace, then allow each bit's lag to
change with a per-change penalty of three mismatches. Compare with a
shared phase model using the first 20 observations as an initial reference.
Predict improved timing on synchronized changes. Explicitly stress with
independent phase switches to expose the structural assumption.

Run python phases.py > phases.jsonl. Fresh seeds 8301–8360. Fixed
first-window alignment failed even on stable worlds (2284 vs 2982 full).
Independent bit tracking scored 2308 vs 2237 decay on repeat, and 2506
vs 2458 on asynchronous changes. The first 20 samples rarely cover every
control sufficiently.
28. Infer the shared alignment from the whole history. Enumerate the
243 relative alignments of six lags modulo three, anchoring the first
to zero, while tracking three possible common phase states. Compare
against independent tracking on both synchronized and asynchronous
worlds. Predict a gain above five points only on synchronized repeats.

Run python align.py > align.jsonl on 8401–8460. Aligned reached 3050/3840
on synchronized repeats vs 2170 per bit, but 2034 vs 2403 when lags
changed independently. Test automatic switching on unseen seeds.
29. Estimate competing phase paths using alternating training observations
as validation. Keep the owner assignment trained on the full training
trace for both. Switch to independent tracking if it wins validation.
Aim for within 3 points of the stronger method in each environment.

Run python switch.py > switch.jsonl. Seeds 8501–8560. The alternating
folds used reduced switch penalties (4 global, 2 individual). The switch
missed the target by scoring 2251 vs 2403 on independent shifts, a
3.96-point gap. Training differences share adjacent sensor readings.
30. Test a calibrated residual gate. Expected mismatch from 20% single
bit errors and 20% jitter is roughly 2(0.2/6)+2(0.2/7) before overlap.
If aligned path mismatch exceeds 14%, fall back to per-bit tracking.
Use the same three-point gate and independently stress higher noise.

Run python gate.py > gate.jsonl. Seeds 8601–8660. The gate matched the
stronger method for stable, shift and repeat, but scored 2297 vs 2526
on individual and 2314 vs 2862 under doubled observation noise. Reject.
31. Test goal-directed execution on independent seeds. Issue requested
toggles once each, ordering longer learned delays first. Compare against
fixed bit order with the same learned owner map. Expect deadline gains
on synchronized repeats. Check state again after all effects finish.

Run python deadlines.py > deadlines.jsonl then python -c 'from deadlines import report;report("deadlines.jsonl")'.
60 worlds per case × all 63 nonempty goal masks. Initial state zero,
training length 160, 20% jitter and 20% one-bit training noise. Each
goal requires toggling specified bits once. Tick 0 is first issuance;
deadline includes tick 5. Reuse per-goal actuator jitter across policies.
Counts are exact on-time, uninterrupted through settling, and eventual.
95% percentile intervals resample paired worlds 10,000 times.

| Changes | Fixed | Aligned | Per bit | True nominal lags |
|---|---:|---:|---:|---:|
| Synchronized | 3097 | 3524 | 3393 | 3525 |
| Individual | 3097 | 3211 | 3292 | 3483 |

Aligned vs fixed +11.30 points (9.60 to 12.96) synchronized and +3.02
(1.61 to 4.39) individual. Per-bit vs fixed +5.16 (3.36 to 7.01)
individual. All settled correctly. No goal achieved by the deadline was
lost subsequently because each required bit changes once. Six simultaneous
goal bits cannot all arrive by tick 5 with strictly positive delays and
one action per tick. The fixed baseline orders by bit ID. No comparison
here establishes optimal scheduling or transfer to general agents.

## Reproduce and interpret

Run the five scripts jitter.py, phases.py, align.py, switch.py, gate.py
to emit the matching JSON lines. Call jitter.report(path) for summed
correct owners, owner-lag pairs, 12-step endpoints, settled endpoints and
split detections. Response prediction comes from changes in observed
six-bit states. A single random bit flips in each corrupted training
reading. Actions enter a queue with probability .2 of a different lag
uniformly chosen from the other two. Evaluation starts empty and freezes
the last nominal regime. Synchronized offsets cycle all six delays by
one modulo three. Individual offsets sampled separately at common breaks
can leave some lags unchanged. All comparisons are simulated.

Aligned tracking minimizes mismatch plus six per shared phase change
by dynamic programming for each relative pattern. This scales as
O(T D 3^D) with D bits in this implementation and is only a small-world
reference. It uses response-time phase estimates even though the true
delays are assigned at issue. The per-bit control allows each bit to
switch separately with a penalty of three. Selection uses no test labels.

NEXT: remove the exponential shared-pattern search via a scalable
factorized or alternating fit. Test independent and partial synchrony
under fresh delays, with matched planning targets and stronger ordering
controls. Prioritize a connection to the actual temporal journal and
conversation benchmarks before extending the simulator further. Preserve
the broader research gates from MULTISTEP.md.

# 140. Durable episode memory for returning and drifting delays

The natural-language branch failed to establish cumulative gains
and has exhausted the independently available update slice. As a
separate and controlled planning test, transfer episode-specific
delay estimates across returning and drifting conditions. Earlier
experiments 25–31 tracked changes within one long training stream.
This benchmark tests cross-episode retrieval, with equal early
probe budgets, versioned memory and out-of-distribution changes.

Freeze seeds 14001–14040. Six archived episodes each provide 96
random actions within one of three rotating delay regimes. Each
evaluation episode starts with an empty queue and 18 fresh probes,
with 10% training observation corruption and issue-time jitter.
All methods get the same known permutation from actions to bits,
which isolates transfer in delay estimation. The model independently
estimates delay 1–3 for each action by mismatch minimization. The
same SQLite file carries six archived estimates plus a deliberately
future row excluded by the query. Compare cold, latest-episode
prior, pooled history, best intact archived episode and editable
prototype. The edit objective adds two mismatch units for every
action whose nominal delay deviates from the candidate profile.
All history methods have the same archive. Reopen the database
before each seed's evaluation. There are stable, recurring older,
two-action drift and unseen regimes (at least three differing
actions from every nominal archived regime). Score 64 held-out
12-step rollouts and 63 distinct goal masks per regime and seed.
Planning orders required actions by decreasing estimated delay,
scores at tick 5 and checks all eventual goals. Actual actuator
jitter is shared across methods, and the true nominal profile is a
diagnostic under stochastic execution.

Prediction. On recurring regimes, the editable episode bank improves
deadline accuracy by at least five points over the best history-free,
recent or pooled control. On partial drift it should improve at least
three points over intact episode retrieval. On novel and stable
regimes it should lose at most two points to the strongest non-bank
control. A bank of whole profiles is only justified if it generalizes
beyond near-perfect recurrence. No action rules, language extraction
or off-policy causal identification are evaluated.

### Result 140
Frozen code b12e436. There were 2,520 deadline attempts and 2,560
rollouts per condition per method. All goals eventually settled
correctly. Deadline successes (stable / recurring / partial / unseen):
cold 2318 / 2269 / 2321 / 2286; recent 2411 / 2233 / 2283 / 2293;
pooled 2375 / 2327 / 2345 / 2307; intact episode
2411 / 2401 / 2306 / 2168; editable episode
2411 / 2390 / 2355 / 2274. The editable bank gained 2.50 points
over pooled on older recurring regimes (95% paired world bootstrap
0.99 to 4.29) and 1.94 points over intact on partial drift
(0.63 to 3.37), both below target. Novel-regime deadline loss against
pooled was 1.31 points (-2.78 to 0). Novel rolled-out endpoint
accuracy also dropped to 1766/2560, below cold 1984/2560. The cost
of a global prototype prior is visible under novel action delays.
Keep exact episode reuse as the recurring-regime control and test
an explicit compatibility gate on held-out seeds.

## 141. Compatibility gate on fresh seeds
Replay the same fixed budgets and four scenarios on seeds
14101–14140. The gate compares the best archived episode's
18-probe mismatch count against cold fitting on those probes.
Use the archive intact up to two excess mismatches, allow edits
through six, and fall back to cold above six. Thresholds are
prespecified here and the fit mismatch is not calibrated confidence.
Use the same cold, latest, pooled, intact and editable comparisons.
Predict that the gate retains stable and recurring deadline accuracy
within one point of intact episodes, gains three points in novel
12-step endpoint accuracy over editing, and loses at most two
deadline points against the strongest non-bank method on partial
and novel regimes. No evaluation outcomes enter the gate.

### Result 141
Frozen code 6c96045. Prediction passes on its point estimates.
Stable deadline change was -.32 points versus intact, recurring
tied intact and beat pooled by 2.26 (95% paired world bootstrap
.75 to 4.05). Partial and unseen deadline changes versus pooled
were -.48 and -.87. Novel 12-step endpoints improved from
1798/2560 to 1974/2560 over edit-only (+6.88 points, interval
2.19 to 11.52). The lower bound is below the 3-point target and
cold remains better on novel endpoints at 2000/2560. Partial
endpoints worsened 2.66 points compared with edit-only
(-4.73 to -.78). This is evidence for compatibility checks in
this simulator, with a measurable partial-drift tradeoff. It
does not establish optimal timing or action transfer.

## 142. Hidden in-flight shift during initial probes
Move from between-episode drift to an unannounced change after
7–11 issues inside the 18-probe window. Already-issued events
retain their old delays. Keep the same jitter, paired goals and
known mapping. Freeze seeds 14201–14240 and stable, partial and
novel switches. Compare full-window and fixed-last-nine cold,
pooled and compatibility-gate controls. An adaptive gate
considers response-time cuts 6, 9, 12 and pays eight mismatch
units for an extra fitted regime. Each cut scores full action
history features, including events issued before the cut.
Predict adaptive gating gains at least two deadline points over
full-window gating on novel switches and loses at most one on
stable worlds. Compare to the strongest suffix control and report
whether the change is detectable before the probe budget runs out.

### Result 142
Frozen code 747b519. The arrival-time adaptive selector chose no
split on any of 120 worlds and exactly tied full-window gating:
2,405 / 2,316 / 2,087 deadlines on stable / partial / novel.
On novel drift, fixed-suffix pooling reached 2,184/2,520 and
cold suffix reached 1,563/2,560 endpoints versus 1,103 for the
adaptive gate. Adaptive minus pooled suffix was -3.85 deadline
points (95% paired seed interval -6.51 to -1.11). Both penalty
and arrival-cut representation could contribute to the failure.
The model cannot use the known simulator ordering in which
already-issued actions preserve their nominal delay.

## 143. Issue-time onset search
Freeze fresh seeds 14301–14340, the same probe and goal budgets and
existing full-window and suffix controls. Instead of dividing
response observations, try onset ticks 6–12. For each archived
pre-onset delay profile, predict its queued arrivals, remove those
observed-bit changes, and fit the post-onset delays to the
remainder. At most three delays per action are scored
independently, with one mismatch unit for deviating from the
pre-onset action's delay and two for adding the split. Require
strict improvement over the best separately fitted one-regime
observation error. If no change passes, use the existing gate.
Predict a >=2-point novel deadline gain over full-window gating
and <=1-point stable loss. Report paired differences against
fixed suffix and count detected changes. Compare issue alignment
and penalty effects jointly here; a penalty-only ablation can
separate them later.

### Result 143
Frozen code 0f2837f. Issue-time alignment found four of 40
novel shifts, and zero of 40 partial shifts and 40 stable worlds.
Novel endpoint accuracy improved from 1,104 to 1,159/2,560 against
full-window gating, but deadline accuracy went from 2,097 to
2,086/2,520 (-.44 points, 95% paired interval -1.23 to .08).
Fixed-suffix pooling scored 2,221 deadlines and fixed-suffix cold
1,556 endpoints. Stable and partial deadline and endpoint counts
tied full-window gating. Hypothesis fails. Most cases are unidentifiable
to this detector on 18 probes, or rejected by its objective. This
test cannot distinguish insufficient information from a poorly
calibrated penalty or prototype mismatch. The archive comparison
fixes the action-to-bit map and no feedback from evaluation is used.

## Reproduction and next experiment

Run the Python regression suite. Use the corpus, CPU MiniLM and
CPU extractive reader assets in asset120.json. Run
python verify_followup.py CORPUS DENSE_DIR READER_DIR for original
asset hashes, the independent split checks, two scored-row replays
per natural-language experiment, blinded audit span verification,
and full deterministic replay of 140–143. Use --full to rerun
every natural-language scoring row, with timings excluded.

NEXT 144. Isolate the in-probe shift failure with a predeclared
probe-budget and penalty ablation on fresh worlds. Use 18, 30
and 48 probes with paired prefix windows and hidden shifts;
compare fixed and issue-aligned cuts under equally strong
penalty-only and oracle-cut diagnostics. Test whether earlier
balanced lag-identifying probes recover enough post-shift signal,
then hold the probe budget fixed to validate any training rule.
Keep equal actions, jitter and goal sets across controls and
measure both deadline and endpoint uncertainty by seed. If real
language work resumes, acquire a separate independent update
corpus or declare a reuse protocol. Preserve the sealed LoCoMo
extraction slice. No end-to-end deployment gate passed in this
round. Relevant gates and storage targets are in MULTISTEP.md.

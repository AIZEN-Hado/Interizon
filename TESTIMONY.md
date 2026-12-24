# Memories testify about each other

## Why this experiment
Why did 204 and 205 stall? Truth came from reading prose, so there were
43 false cases. What memory has truth we can compute? One that says what
the code did: "this call returned that". Run it again and we know.

Why not just recheck every memory whose code changed? Dependency tracking
does that (testmon, EA-Graph, Tether). In our design data 57% of memories
ran edited lines after one yearly release and only 4% of those had
broken. In networkx it was 97% and 1%. The dependency is real; the alarm
is nearly empty.

Why check them in any fixed order? ERRAND (arXiv 2609.29545) prices
rechecks but declares items independent. PACMI and Tether pass
invalidation down stored links. None that we found in a short search lets
the outcome of one recheck change belief about other memories that share
a possible cause. Adaptive test prioritisation and spectrum-based fault
localisation in software testing use related feedback, so the principle
is borrowed; its use for agent memory is what we test.

## 206. Setup
A memory is a runnable docstring example and the output it really gave,
recorded with the lines it ran. Truth: the same code, same dependencies,
next or next-but-one yearly release, same output or not. Python 3.9 with
pinned packages (env206.txt). Dropped: unstable or timed-out outputs, and
memories whose subject no longer exists, since a lookup finds those.

Engine (field206.py), no language model:

    logit P(m is broken) = prior(m) + f(m),  f ~ GP(0, 16 K)

The prior is a noisy-or over the edits m ran through, learned on other
projects. K is the similarity of the edited blocks two memories ran, rare
blocks counting more. After each 1% of the store is rechecked, f is
refitted, so a broken memory raises suspicion of those sharing its edits
and an intact one lowers it.

Design projects (14): networkx fonttools nltk pandas scikit-image mpmath
pint boltons pyrsistent arrow more-itertools toolz natsort construct
humanize dask (inflect would not import). Nine had a jump with 30 or more
memories and a broken one: 74 jumps.

### What design taught, including failures
- A bug in our namespace first made 51% of pandas memories look broken.
- Version 1 blamed individual edits (vouch206.py). It lost to a simple
  neighbour rule: one odd edit absorbed all the blame.
- Version 2 shares belief between memories and roughly ties that rule.
- The engine's own estimate of what is still broken is a poor guide to
  stopping: worse than rechecking everything that ran edited lines.
  Dropped. A plain rule, stop after 20% of the store in a row is intact,
  did better and is tested instead.

## Frozen predictions
16 projects named in harvest206.py, not installed when this was
committed. Each counts once; intervals resample projects. Jumps with at
least 30 memories and one broken.
1. One release on, 1% to 10% of memories are broken, at least 40% ran
   edited lines, and under 15% of those are broken.
2. Main: after rechecking 10% of the store, the engine has found at least
   .12 more of the broken memories than "edited lines ran", lower 95%
   limit above 0.
3. Main, the value of testimony: at 20% it has found at least .04 more
   than the same learned risk without testimony, lower limit above 0.
4. It is within .05 of the neighbour rule on the same risk at 20%.
   If so, the principle works and our equation is not needed for it.
5. The stopping rule finds at least 90% of broken memories while
   rechecking at most 45% of the store.
If 3 fails, memories do not usefully testify and we say so.

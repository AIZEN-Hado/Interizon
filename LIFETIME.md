# A multi-tier code memory over a library's whole life

## Why this experiment
Experiment 206 ranked rechecks after one upgrade. Why is that not enough?
A real memory lives through many upgrades, keeps gaining facts, and only
the facts a task needs matter. And the rule that did most of the work,
"suspect what ran an edit few others ran", was noticed after looking at
the results. It needs its own test, inside the memory it is meant for.

## The memory (code_memory.py, SQLite, no language model)
| Tier | What it holds |
|---|---|
| Episodic | every observation, append only: question, answer, release, lines it ran, and whether it was new, confirmed or changed |
| Semantic | current answer, release that last confirmed it, current doubt |
| Working | one session: the answers a task needs and which to recheck first |
| Procedural | the rule turning code edits into doubt, stored by name |

    doubt(m) = sum over edits m ran since last confirmed: 1 / (memories that ran that edit)

Rechecking a memory writes a new episode with a fresh trace and resets
its doubt. A changed answer supersedes the old one; history stays.

## 207. Setup
Up to nine yearly releases per library. In each release every example in
the documentation becomes a memory once, and all known memories are rerun
to get the truth. After each release the reader has 10 tasks of 20
remembered answers, popular ones more often. It may recheck 1, 2 or 4,
then uses all 20. A mistake is using an answer that release no longer
gives. All rules get the same tasks and spend the same rechecks. Ten
seeds. Releases with under 40 usable memories are skipped, as are answers
that are unstable or whose subject is gone.

Rules: never recheck; by chance; oldest confirmation first; edited lines
ran (dependency tracking); the same, oldest first; most edits; rare
edits; learned risk from 206.

### What design taught (10 libraries already used before)
- Share of mistakes avoided at 1, 2 and 4 rechecks of 20: rare edits
  .490 .636 .798, edited lines .397 .573 .769, oldest .262 .439 .660.
- Rare edits lost to edited lines on dask, music21 and boltons.
- Letting past changes of a memory, or of its module, raise its doubt
  added .01. Softer weights (square root) lost .02. Neither was kept.

## Frozen predictions
Twenty libraries not used before, chosen by name only: nibabel rdflib
pgmpy tslearn imbalanced-learn libpysal geopandas shapely werkzeug
python-stdnum tabulate librosa bitstring nilearn lifelines pymatgen
scikit-bio qutip gensim numpy. Only their dependencies were installed
when this was committed (env207.txt). A library counts if its life is
harvested within 90 minutes in this order, and a never-rechecking reader
makes at least one mistake. Each counts once; intervals resample
libraries.
1. Never rechecking causes 2 to 12 mistakes per 100 answers used.
2. Main, 1 recheck of 20: rare edits avoid at least .05 more of the
   mistakes than edited lines, lower 95% limit above 0.
3. At 1 of 20 rare edits avoid at least .10 more than oldest first,
   lower limit above 0.
4. At 1 of 20 the learned risk is within .05 of rare edits, so training
   is not needed.
5. At 2 of 20 rare edits avoid at least half of all mistakes.
If 2 fails, plain dependency tracking is as good inside a real memory.

### Amendment before any outcome was opened
The harvest log, which shows only versions that would not install or
import and the number of memories, made clear that about half of the
twenty libraries could not be followed on this setup. Ten more were
added, by name only: zarr pydicom obspy unyt biotite sktime passlib
mapclassify category-encoders textblob. Same rules, same predictions,
another 60 minutes. No simulation had been run on any of the thirty.

## 207. Result
Fifteen of the thirty libraries counted (nine of the first twenty, six of
the added ten); the rest had under 40 usable memories, would not run, or
never broke. 110,000 answers used per rule. Replay from the harvested
lives under another hash seed is byte-identical.

Share of mistakes avoided, mean over libraries:

| Rule | 1 recheck of 20 | 2 of 20 | 4 of 20 | mistakes per 100 at 2 of 20 |
|---|---|---|---|---|
| never recheck | 0 | 0 | 0 | 8.95 |
| by chance | .204 | .388 | .653 | 5.10 |
| oldest first | .305 | .503 | .716 | 4.03 |
| edited lines ran | .363 | .554 | .769 | 4.26 |
| edited lines, oldest first | .352 | .563 | .779 | 3.86 |
| most edits | .433 | .608 | .795 | 4.29 |
| **rare edits** | **.483** | **.652** | **.848** | **3.62** |
| learned risk | .466 | .640 | .850 | 3.37 |

1. Held: 8.9 mistakes per 100.
2. Held, barely: +.120 [.003, .242] over edited lines at 1 of 20.
3. Held: +.178 [.053, .315] over oldest first.
4. Held: learned risk is .017 lower. No training needed.
5. Held: .652 [.540, .763].

### Trying to break it (after seeing the result)
- At 1 of 20 the lead over edited lines is fragile. Rare edits won in 10
  of 15 libraries. A signed-rank test gives p = .06. Without mapclassify
  the interval is [-.019, .176]; without the three libraries that had a
  single release it is .050 [-.058, .152].
- At 4 of 20 it is firmer: +.079 [.029, .137], 12 of 15 libraries,
  p = .013, and it survives leaving out any one library.
- Against "edited lines, oldest first", a control we had not named in the
  predictions, the lead is unproven at 1 and 2 of 20 and holds at 4:
  +.069 [.024, .121].
- It lost on libpysal, rdflib, unyt, sktime and biotite.

## What stands and what does not
- Stands: a multi-tier memory that traces what each fact depended on, and
  rechecks the most doubtful few, avoids about 65% of stale answers for
  two rechecks per twenty, on libraries never used for design. It needs
  no language model and no training, and beats rechecking by age.
- Partly stands: preferring rare edits over plain dependency tracking.
  Clear with four rechecks, fragile with one or two.
- Not tested: a real language-model agent, notes in prose, other
  languages. Tasks and popularity are simulated; the memories, code
  changes and broken answers are real. Rechecks assume the fact can be
  run again.

Replay: life207.py WORK PYTHON39 SITES name=module,... then
agent207.py WORK/life name,name,...

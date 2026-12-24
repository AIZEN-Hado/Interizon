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

# Finding the few memories a coding task needs

## Why this experiment
A memory that never forgets still has to hand a coding agent something
that fits in its context window. Given only the words of a task and a
token budget, does the memory bring back the functions the task went on
to edit? And does remembering past tasks help, or is searching the code
enough?

## The engine (find.py, numpy, no language model)
| Tier | What it holds | What it says about a task |
|---|---|---|
| Semantic | every function as it is now: path, name, source | words shared with the task; name or path said outright |
| Episodic | every past commit: message and functions touched | similar past tasks vote for what they touched; how recently and often each function and file was edited |
| Working | what fits in the budget | best score per square root of token first, each with its reason |

Thirteen numbers per function, one fixed weighted sum (find.json). Words
that most past commit messages use (fix, add) count for less, and words in the first
line count double.

## 210. Setup
A task is a real non-merge commit that changed 1 to 8 existing functions
in non-test Python files, with a message of at least five words. The
query is the message. Needed are the functions it changed or removed,
as they stood in its parent. The memory holds the parent's functions and
up to 2,500 earlier commits reachable from that parent, nothing else. 80 tasks per
project, drawn with a fixed seed from the latest 2,000 commits (or the
later half of a shorter history). Budgets of 2,000, 8,000 (main) and
32,000 tokens, counted as characters / 4; a function is fetched whole or
not at all. Measure: share of needed functions fetched, and of needed
files with any function fetched. Each project counts once; intervals
resample projects.

Messages may give the answer away. So tasks are also reported when the
message contains no needed function's name or file stem, in any case and
even inside a longer word ("unnamed").

One kind of evidence each, at its own best packing: recently edited, often edited, BM25 over
function source, over names, over paths, over past messages with votes
for what those commits touched, and BM25 over path, name and source
together. Two more controls: that last one with the word weighting, and
the engine trained the same way on the text evidence alone.

### What design taught (13 projects, 1,040 tasks, 473 unnamed)
Share of needed functions fetched at 8,000 tokens, each project held out
of the training of its own weights:

| | all | unnamed |
|---|---|---|
| often edited | .087 | .103 |
| recently edited | .206 | .252 |
| similar past tasks | .496 | .449 |
| BM25, source only | .679 | .609 |
| BM25, path + name + source | .752 | .667 |
| the same, words weighted | .763 | .670 |
| trained, text evidence only | .794 | .668 |
| **trained, text + past commits** | **.835** | **.728** |

- The best single baseline was not the obvious one: putting path and
  name into the searched text added .07 to plain source search.
- Training on text alone helped only when the task named its target. On
  unnamed tasks the whole gain came from past commits.
- Without similar past tasks .804 / .681; without edit history .817 /
  .711; without names said outright .822 / .732.
- Failed: merging rankings without training (.581, worse than one
  search); word-to-code links learned from past commits, neighbours by
  call and by shared commits, and BM25 over whole classes and files
  (each within .003 of not having it); boosted trees (.819, no better
  than a sum). None was kept.
- Why it misses: short messages whose words are not in the code ("no
  need to rename locals"), one task that edits scattered functions,
  constructors next to the function that is described, and functions of
  thousands of tokens.
- The choices above (features, packing) were made on the same 13
  projects, so the design figures flatter the engine somewhat.

## Frozen predictions
Sealed projects: werkzeug httpx black pydantic matplotlib scikit-learn
sqlalchemy. Weights in find.json. Nothing has been computed on them.
"Single" is BM25 over path, name and source. At 8,000 tokens unless said.
1. The engine fetches at least .75 of the needed functions.
2. Main: at least .05 more than single over all tasks, lower 95% limit
   above 0.
3. At least .03 more than single on unnamed tasks, lower limit above 0.
4. Past commits matter: on unnamed tasks at least .03 more than the
   engine trained on text alone, lower limit above 0.
5. At 2,000 tokens at least .06 more than single over all tasks, lower
   limit above 0.
6. At least .90 of the needed files, but less than .04 more than single.
If 2 fails, plain search over the code is the thing to ship.

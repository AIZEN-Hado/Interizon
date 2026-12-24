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

## 210. Result
560 tasks, 316 of them unnamed. Opened once, no changes afterwards. A
second run under another hash seed is byte-identical. Rebuilding the
memory from the parent alone gave exactly the same scores on 20 of 20
design tasks tried.

Share of needed functions fetched, mean over the seven projects:

| | 2,000 all | 8,000 all | 8,000 unnamed | 32,000 all |
|---|---|---|---|---|
| often edited | .020 | .073 | .076 | .233 |
| recently edited | .048 | .132 | .148 | .332 |
| similar past tasks | .256 | .407 | .389 | .576 |
| BM25, source only | .375 | .579 | .520 | .738 |
| BM25, path + name + source | .443 | .630 | .560 | .790 |
| the same, words weighted | .459 | .663 | .587 | .816 |
| trained, text evidence only | .504 | .698 | .596 | .837 |
| **trained, text + past commits** | **.513** | **.728** | **.638** | **.874** |

1. **Failed**: .728 [.668, .794], not .75.
2. Held: +.098 [.062, .135] over the best single search, ahead in all
   seven projects.
3. Held: +.078 [.029, .124] on unnamed tasks, ahead in six of seven.
4. Held, barely: past commits add +.042 [.004, .072] on unnamed tasks.
5. Held: +.070 [.035, .105] at 2,000 tokens.
6. **Failed** by .001: .899 [.847, .948] of the needed files, not .90.
   The second half held: +.028 [.003, .056] over single.

### Trying to break it (after seeing the result)
- The lead over single search at 8,000 survives leaving out any one
  project, for all tasks (worst +.085 [.053, .118]) and for unnamed ones
  (worst +.067 [.014, .118]).
- Part of the lead is only better word weighting, which needs no
  training. Over that control it is +.065 [.036, .096], and +.051
  [.012, .084] on unnamed tasks.
- The gain from past commits is fragile. Without werkzeug it is +.037
  [-.006, .071] on unnamed tasks; it was nil on sqlalchemy and negative
  on scikit-learn. At 2,000 tokens it is unproven: +.009 [-.021, .046]
  over all tasks. At 32,000 it is firmer: +.037 [.021, .055].
- At 2,000 tokens the lead over single search on unnamed tasks is also
  unproven: +.027 [-.025, .082].
- Of 1,169 needed functions 359 were missed. For 227 of those the right
  file was already represented; 28 were longer than 2,000 tokens.

## What stands and what does not
- Stands: on projects never used for design, 8,000 tokens chosen by the
  engine held about 73% of the functions a real task went on to edit,
  against 63% for the best single search. It needs no language model.
- Partly stands: remembering past tasks helps beyond searching the code.
  Small on average, clear with a large budget, unproven with a small one,
  and it did not help in every project.
- Does not stand: "at least three quarters". Design figures were about
  .1 too high for these projects.

## Limits
- A commit message is written after the work and knows more than a
  request does. Real requests should be harder. The unnamed column is
  closer, not the same.
- Only edited functions count as needed. An agent also has to read code
  it does not edit, and new functions, class bodies and other files are
  not covered. No agent was run, so better fetching has not been shown
  to give better patches.
- Python only, 20 well-known projects, one budget estimate (characters
  / 4). Seven projects give rough intervals.
- Weights expect some history. The value of a young memory with few past
  commits was not measured.
- The score ranks candidates. It is not a calibrated probability.

## Prior art
None of the parts is new. Finding the code a report is about is
bug localisation, where text search over files, similar earlier reports
and edit history have long been combined (BugLocator, BLUiR, AmaLgam;
learning to rank by Ye and others). Mining past commits for what changes
together goes back to Zimmermann and others. Repository-level retrieval
for language models (RepoCoder, SWE-bench with BM25, Agentless and
similar) asks the same question with models in the loop. These are cited
from memory and were not rerun here. What is measured here is one
combination, whole functions under a token budget, with the memory cut
at the task's parent and unnamed tasks kept apart.

Replay: mine210.py REPOS DATA name,... then find210.py fit DATA,
find210.py check DATA, find210.py test DATA. Tests: python -m unittest
test_find.

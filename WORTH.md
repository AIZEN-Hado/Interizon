# What is worth keeping

## Why this experiment
A coding agent can write a note about every function it works on, but its
memory has room for only some of them. The gate (GATE.md) left "worth" as
"drop repeats". Git can teach more, with free labels: was this function
edited again by later work? If so, a note about it was needed again.

## 209. Setup
Each project's history is replayed in order: non-merge commits that touch
non-test Python. An item is a function or method that some commit edited.
Every 200 commits each rule chooses what to keep: 5%, 10% or 25% of the
functions seen so far that still exist. A need is an edit of an already
known function in the next 200 commits. The measure is the share of needs
that were in the kept set; each project counts once, and intervals
resample projects.

- Files are followed through renames. A function renamed inside its file
  counts as a new one.
- Commits editing more than 50 functions (reformatting) are neither needs
  nor a sign of interest.
- No future: features at commit t are computed before commit t+1 is read.
  Replaying only the first half of a history gives bit-identical
  features; this is checked on every project and in test_worth.py.

Simple rules: chance, most recent, most edits, busiest file, most widely
named, longest function, fading edits (each edit loses half its weight
every so many commits), and products of these.

Learned rule: Poisson regression on 47 features: age, time since the last
edits, fading edits of the function, its file and its folder at eight
speeds, authors, message words (fix, add, tidy), size and growth, size of
the commits, how many files name it, activity of functions edited
together with it.

### What design taught (13 projects)
Share of needs met at 5%, 10% and 25% room; the learned rule is always
scored on a project it did not train on:

| Rule | 5% | 10% | 25% |
|---|---|---|---|
| chance | .053 | .102 | .250 |
| most recent | .145 | .248 | .473 |
| most edits | .220 | .335 | .549 |
| longest function | .221 | .344 | .582 |
| fading edits, half-life 400 commits | .234 | .349 | .558 |
| fading edits x lines | .251 | .378 | .603 |
| fading edits x lines x busy file^.3 | .253 | .380 | .609 |
| learned | .258 | .385 | .622 |
| perfect foresight | .524 | .734 | .952 |

- Keeping the most recent, what a context window does, is a poor rule.
- The length of a function alone, with no history, does as well as its
  whole edit history. Multiplying the two gives most of the gain.
- Half-lives from 200 to 800 commits are equally good.
- File activity on its own is poor; as a mild factor it adds .003.
- Failed: boosted trees were no better than the regression (.002 worse at
  10% on ten projects). Message words, authors and co-edited functions
  added nothing visible.
- The learned rule leads the best simple rule by .005 [.000, .009] at 10%
  and .013 [.008, .019] at 25%. The simple rule's constants were tuned on
  these same projects, so its numbers are slightly flattering.
- If notes cost room by the length of the function, multiplying by length
  is a mistake: dividing is right. At 10% of all lines, fading edits x
  busy file^.3 / lines meets .188, learned .196.

## Frozen predictions
Seven sealed projects, not looked at: werkzeug httpx black pydantic
matplotlib scikit-learn sqlalchemy. "Simple" is fading edits x lines x
busy file^.3, exactly as shipped in worth.py. "Learned" is
model209.json, trained on the thirteen design projects.
1. Main, 10% room: learned leads simple by less than .010, so the simple
   rule ships. Learned replaces it only if the lead is at least .010 with
   a lower 95% limit above 0.
2. At 10% simple meets .33 to .45 of the needs.
3. At 10% simple leads fading edits by at least .015, lower limit above 0.
4. At 10% simple leads most recent by at least .09 and most edits by at
   least .025, both lower limits above 0.
5. At 25% learned leads simple by .003 to .025, lower limit above 0.
6. At 10% the longest function is within .03 of fading edits.
7. When room is counted in lines, 10%: the simple per-line rule meets .14
   to .24 and learned leads it by less than .02.

### Amendment before any outcome was opened
Mining printed the number of commits per sealed project. httpx has 782,
too few for the side measure "needed within 1000 commits"; a project with
no needs to count was scored as zero (it already happened to click in
design). Such projects are now left out of that side measure. The model,
rules, predictions and main measures did not change.

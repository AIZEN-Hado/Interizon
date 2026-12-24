# A project too long for a summary

## Why this experiment
In 211 a plain summary and our memory tied, because everything fitted in
a summary. A real project runs for many sessions. What then?

## 212. Setup
One invented project of a ferry company, 16 areas, 75 sessions, a log of
65,000 tokens. In it 135 rules, decisions, facts and failures, each said
once, six of them changed later. Items, log, code and tasks were written
by us; the filler in the log is generated.

Six later tasks, each in one area, whose request only says to stick to
what was agreed. Hidden tests check 48 things that only the history
tells; a sensible solution without it passes 2.

Three ways to know the history, 18 fresh agents:
- summary: at most 600 tokens, written by an agent that read the whole
  log and did not know the tasks
- memory: the journal, recorded from the same log by two agents, one per
  half, who did not know the tasks either; the reader gets 600 tokens
  chosen for the request (`focus`) and may look things up
- log: the whole log on disk, free to read or search

`focus` was written before the tests but by the same author who knew the
areas. It was tuned on nothing. Model alias "sonnet" for all agents.

## Frozen predictions, before any agent was run
A task counts once; intervals resample the six tasks.
1. Main: memory passes at least .25 more of the history tests than the
   summary, lower limit above 0.
2. Memory passes at least .85.
3. Memory is within .10 of the log.
4. Memory uses fewer tokens per run than the log.
5. All six changed rules are followed in their new form with memory.
If 1 fails, lookup has no advantage over a summary even here. If the log
does better than memory, searching raw logs is the simpler answer.
600 tokens was chosen so that the history does not fit; with room for
everything a summary would tie again, as in 211.

### Amendment, after the notes were written and before any reader ran
The first design was wrong. The agent wrote 135 records into 600 tokens
of shorthand, and by reading it we saw that all 48 tested things are in
it. The 18 runs would have ended in a tie, so they were not started. So:
135 facts of this kind DO fit in 600 tokens. That is a point for summaries.

The project now goes on: 80 more sessions, 20 more areas, 200 more
records, none about the six tasks and none changing an old rule
(items2.py). Summary and journal are carried on the usual way, each by
one fresh agent: one gets the old summary and the new log and brings the
summary up to date within the same 600 tokens; the other adds to the
journal. 335 records, 95,000 tokens of log. Predictions stay as they are.
This was made harder until a summary has to leave things out; the result
is about that case only, and the size where it starts depends on the
budget.

Readers got their prompt as task.md in their folder, the same way for all.

## 212. Result
18 readers, none void: no hidden file was opened during the runs, by file
access times.

| | summary | memory | log |
|---|---|---|---|
| things from the history that were followed | 33/48 | **48/48** | 47/48 |
| mean over tasks | .697 | 1.000 | .979 |
| tasks with nothing missed | 2/6 | 6/6 | 5/6 |
| what the request itself asked | 6/6 | 6/6 | 6/6 |
| tokens per run, thousand | 133 | 157 | 164 |

All five predictions held.
1. Main: memory over summary +.303 [.125, .481].
2. Memory 1.000.
3. Memory minus log +.021 [.000, .062].
4. 157 against 164 thousand tokens. Nearly all of it is a fixed part every
   run pays; above the summary runs it is about 24 against 31.
5. All six changed rules were followed in their new form.

The summary lost whole tasks' worth of detail (quay board 3 of 8) and
nothing on others (refunds, points): what survives is what the writer
happened to keep. Its readers filled gaps with sensible guesses, such as
one hour instead of 45 minutes, and mostly said so.

- Stands: once a history no longer fits in a summary, a journal that is
  searched by request keeps what the summary drops.
- Does not stand: that our memory is better than searching the raw log.
  47 against 48 is a tie; the one miss is a reading of an ambiguous
  request. An agent that can search all old logs does as well here.
- Why might that change? The log is 95,000 tokens, uses the same words as
  the requests, and changes only six rules. Where logs are gone, far
  larger, worded differently, or full of contradictions, searching should
  get harder. Not tested.
- Limits: one run per cell, one model, one invented project, clean and
  short sentences in the log, tasks and facts by the same author. The
  test was made harder once, before the readers ran, see the amendment.

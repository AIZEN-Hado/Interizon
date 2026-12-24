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

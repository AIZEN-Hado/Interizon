# A project too long for a summary

## Why this experiment
In 211 a plain summary and our memory tied, because everything fitted in
a summary. A real project runs for many sessions. What then?

## 212. Setup
One invented project of a ferry company, 16 areas, 68 sessions, a log of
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

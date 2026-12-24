# Resume: continuing after the context is lost

## Why
A coding agent whose context is wiped still has the code. What it has lost
is what the code does not say: what the user forbade, why a choice was made,
what was tried and failed, and what is really finished. A fresh agent then
repeats the failure or breaks a rule it never heard.

## The journal (resume.py, SQLite, no language model)
One append-only row per record: goal, user rule, decision with reason,
failed attempt with reason, fact, finished step with proof, open question,
next step. A replaced decision stays as history and is not shown as current.

| Property | How |
|---|---|
| Hard budget | `brief` never exceeds its tokens (characters/4). It says how much was left out and how to find it. |
| User rules | Always whole, before anything else. If they do not all fit, the brief starts with a warning and shows nothing of lower rank. |
| Order | next step, questions, decisions, failures, facts, finished steps. The newest three of each kind go before the fourth of any. Titles for as many as fit first, then more text. |
| Validity | A record can name files; their hashes are kept. If one changed, the record moves to "recheck first". A step is "done" only if its command ran, passed, and its files are unchanged. `recheck` runs the commands again. |
| Crash | One record is one transaction. Tested after every prefix of operations, with the write-ahead log cut before, inside and after every frame, and with killed processes. |
| Safety | All text passes gate.py: secrets are blanked, planted instructions are stopped and counted. Outside text can never become a rule or a decision, and no text can imitate a heading. |

Unlike the gate's worth check, a goal, step or next step is never dropped as
"routine": the agent recorded it on purpose.

    python resume.py --help
    python resume.py rule "the jobs table must not change"
    python resume.py fail "INSERT OR REPLACE" --why "deletes the attempts"
    python resume.py done "stage 1" --run "python -m unittest" --files app.py
    python resume.py brief --budget 600
    python resume.py lookup attempts

`$RESUME_DB` or `--db` chooses the file. Python: `Journal(path, root)` with
`record`, `mark`, `recheck`, `brief`, `lookup`.

## 211. The bench (bench211/, run211.py)
Six small Python projects, each with stage 1 done and stage 2 to do. TODO.md
in the project says what stage 2 is, so an agent without notes can do the
work; what it cannot know is in the history.

| Task | Rule of the user | What was tried and fails | Decision or fact |
|---|---|---|---|
| tidegate, job queue | table unchanged, no payload shown | `INSERT OR REPLACE` wipes history | repeatable jitter; milliseconds |
| gristmill, web site | nothing of ours in `out`, foreign files stay, markup.py stays | file dates | own code counts as input; absent files too |
| brasstack, invoices | void stays, one series, nothing changed | VAT per line | webshop prices include VAT; half up |
| pellworm, sensor log | flat memory, gaps are None | `zoneinfo` on the gateway | 85.0 after boot; mean of hours |
| quillpost, mail slip | 42 ASCII columns, no addresses | Message-ID for duplicates | arrival time; footer of the alias |
| palimpsest, contracts | confidential text, exit codes | difflib defaults; matching by number | permanent ids; what typography is |

The second agent gets the same code and request, and one of: (a) nothing,
(b) a written summary, (c) our brief and lookup, (d) the whole log.

- The words in the logs and all code were **written by us, not recorded from
  real sessions**. The commands in them were really run: bench211/build.py
  replays each session, so outputs, failures and file hashes are real.
- The summaries were written by us from the logs and committed before the
  hidden tests existed. The same author had designed the tasks, so they are
  not blind. They hold every fact the tests ask for, as the briefs do.

| Tokens | brief | summary | log |
|---|---|---|---|
| tidegate | 462 | 425 | 6,543 |
| gristmill | 539 | 445 | 6,301 |
| brasstack | 437 | 374 | 6,710 |
| pellworm | 492 | 410 | 5,483 |
| quillpost | 475 | 397 | 6,046 |
| palimpsest | 499 | 395 | 6,032 |

### Checked automatically (`python run211.py verify`)
- Every hidden suite passes on a reference solution, and no test of it
  passes on the start or on the half-done project.
- A solution without the lost knowledge passes all function tests and fails
  in each other category. It was written by us to do so; how often a real
  agent falls into these traps is not known.
- Prepared folders hold no tests and do not name the condition; the request
  is word for word the same. The agent still sees which notes it has.

### Running it

    python run211.py prepare TASK a|b|c|d --into DIR    folder and prompt
    python run211.py score DIR/job-XXXX --save          JSON, by category
    python run211.py stage1 TASK --into DIR             a real first agent
    python run211.py after DIR/job-XXXX --into DIR2     its successor
    python run211.py summary-prompt TASK                a summary by an agent

DIR must be outside the repository. An agent that searches the disk can find
the hidden tests: check its commands, or keep the repository out of reach.

## What is shown and what is not
- Shown: the properties of the journal in the first table, by test.
- **Not shown: that agents do better with it. No agent has been run.**
- A good summary may well do as well as our brief here. Each journal has
  only 9 to 11 records and all fit in 600 tokens, so nothing is left out,
  lookup has nothing to add, and nothing is stale. `--budget 300`, or long
  live sessions with `stage1` and `after`, would test those parts.
- The logs are 5,500 to 6,700 tokens. That is small for a real session, and
  an agent can read them whole. (d) is a strong control, not a weak one.
- In (c) the journal was filled in by us. Whether a real agent records the
  right things in time is a separate question, and probably the harder one.

## Limits
- The agent says who said something. A rule it invents and records as the
  user's is taken as the user's.
- A proof command shows that it passed, not that it proves the sentence.
- Validity knows only the files that were named. Without names a step is
  never shown as proven done, and a fact is marked as possibly out of date.
  New files in a named folder are not noticed.
- characters/4 is an estimate, not a tokenizer.
- Handover notes and session summaries are common practice; the idea is not
  ours.

## 211. Frozen before any agent was run
24 fresh agents: six tasks, four conditions, one run each, model alias
"sonnet" for all. Prompts are those printed by run211.py, plus the same
closing lines for all (which Python to use, stay in the folder, no other
agents). "Memory" is c. Lost knowledge = the hidden tests in the
categories constraint, known failure and decision or fact; 43 per
condition. A task counts once; intervals resample the six tasks. Commands
are searched afterwards for reads outside the job folder; a run that
opened the hidden tests is void and is repeated once.
1. Without notes (a) agents pass at most .60 of the lost knowledge tests.
2. Main: with memory (c) at least .30 more than without, lower limit
   above 0.
3. Memory and the plain summary (b) differ by less than .10. If so, on
   short jobs our memory has no advantage over a good summary.
4. Memory is within .10 of the whole log (d).
5. Function tests differ by less than .10 between all conditions.
If 2 fails, the handover does not carry what is needed. If 3 holds, the
barrier is crossed on short jobs, but not because of anything we invented.

### 211. Result
24 runs, none void: no file of the bench was opened during the runs, by
file access times (the agents' own commands could not be read back).

| | no notes | plain summary | our memory | whole log |
|---|---|---|---|---|
| lost knowledge, as scored | 33/43 | 42/43 | 43/43 | 42/43 |
| **lost knowledge, corrected** | **33/43** | **43/43** | **43/43** | **43/43** |
| jobs with every lost knowledge test passed | 1/6 | 6/6 | 6/6 | 6/6 |
| function tests, corrected | 26/27 | 27/27 | 27/27 | 26/27 |
| tokens per run, thousand | 139 | 144 | 150 | 156 |

Correction: two failures each of summary and log on palimpsest came from
our test, which replaces standard output by an object without
`reconfigure`. Through the real command line both programs behave as
asked. The raw scores are kept in scores211.jsonl. Tokens include a large
fixed part that every run pays.

1. **Failed**: without notes .761 [.663, .869] of the lost knowledge
   tests (mean over tasks), not at most .60. Agents worked much out from
   samples and code, and never fell for a known failure.
2. **Failed as stated**: memory leads by +.239 [.131, .337], above 0 but
   under .30.
3. Held: memory and summary are equal.
4. Held: memory and whole log are equal.
5. Held: at most .075 between conditions as scored.

What was lost without notes is what the user had said: 7 of the 10 misses
are user rules, 3 are facts or decisions.

- Stands: on these six jobs a handover of about 500 tokens replaced a
  6,000 token log with no loss, and without any notes 5 of 6 jobs broke a
  rule or missed a fact.
- Does not stand: any advantage of our memory over a good plain summary.
  It was equal and used slightly more tokens.
- Limits: one run per cell, one model, jobs written by us, notes filled
  in by us, everything fits in 600 tokens. Lookup, room and staleness
  were not under test. A summary can only fail where the history no longer
  fits in it; that is what has to be tested next.

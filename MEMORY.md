# The memory of a coding project, all parts together

Goal: a coding agent whose context was wiped continues the job correctly.

    update -> gate.py -> tiers -> wake -> fresh agent
                                   ^ inside one hard token budget

| Part | File | What it does | Evidence so far |
|---|---|---|---|
| Gate | gate.py | safety, proof, basic worth | exploratory, GATE.md |
| Worth | worth.py | which functions deserve notes when room is short | 209, WORTH.md |
| True | code_memory.py | which old answers to recheck after changes | 207, LIFETIME.md |
| Find | find.py | the code a task needs, within a budget | 210, FIND.md |
| Resume | resume.py | goal, rules, decisions, failures, next step | 211, ties with a plain summary, RESUME.md |
| Front door | project_memory.py | `wake`: handover plus code in one budget | unit tests, two real projects by eye |

On projects never used for design: with room for 10% of functions, the
learned worth rule keeps 39.5% of those edited again, the simple one
38.0%, keeping the most recent 23.5%. With 8,000 tokens, find fetches 73%
of the functions a real past task edited; the best single search 63%.

## Not joined yet
code_memory.py is a separate store: `wake` does not show rechecked
answers. `worth` ranks functions but does not yet prune the journal.

## Tested with real agents (experiment 211, RESUME.md)
Six half-done jobs, fresh agents. Without notes they kept 33 of 43 pieces
of lost knowledge; with our handover 43, with a plain summary 43, with
the whole log 43. Notes matter. Ours are not better than a good summary
when everything fits in one.

## Not shown
Whether the memory beats a summary when the history is far too long for
one: many sessions, many rules and facts, only a few needed at a time.

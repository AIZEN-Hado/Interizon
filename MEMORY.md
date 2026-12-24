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
| Resume | resume.py | goal, rules, decisions, failures, next step | unit tests only, RESUME.md |
| Front door | project_memory.py | `wake`: handover plus code in one budget | unit tests, two real projects by eye |

On projects never used for design: with room for 10% of functions, the
learned worth rule keeps 39.5% of those edited again, the simple one
38.0%, keeping the most recent 23.5%. With 8,000 tokens, find fetches 73%
of the functions a real past task edited; the best single search 63%.

## Not joined yet
code_memory.py is a separate store: `wake` does not show rechecked
answers. `worth` ranks functions but does not yet prune the journal.

## Not shown
No AI agent has used this memory. Whether it helps one continue after a
wipe is experiment 211: six tasks in bench211/, run by run211.py, against
no notes, a good plain summary, and the full log. The summary holds
everything that is tested, so it is a hard rival and a tie is likely on
these short tasks.

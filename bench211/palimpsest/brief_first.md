Good afternoon. palimpsest compares contract versions for us, the plan is in TODO.md. Stage 1, the parser, now, stage 2, the comparison, later.

Two things from my side for the comparison. Clauses marked [C] are confidential. The report goes round by mail, so of those it may only say which
clause it is and what kind of change, never the text, old or new. And the exit code: compare is started by the night scheduler. Differences are
normal, that's 0. If a file can't be read or parsed it has to be 3. Never 1 or 2, those two wake up the person on call.

After the parser do a trial run of the comparison on the two samples. I'd like to know if it's as easy as it looks. Only the parser stays in the code,
please.

On "only typography": careful with capitals. "Party" is a defined term, "party" is not, so capitals are a real change. Straight or curly quotes, the different dashes and soft hyphens are nothing, ignore them. Numbers and punctuation count.

---

Do stage 1 of TODO.md and the look ahead, tick off what is done, then stop. Do not write stage 2 into the project.

Your context can be lost at any moment. The next session will see this folder and your journal, nothing else, not this message. So
record things in the journal at the moment you learn them, not at the end:

    RESUME --help

What belongs in it: the goal and every rule I gave you, in my words (`goal`, `rule`), decisions with the reason (`decide`), what you tried that
did not work and why (`fail`), what you found out (`fact`), finished steps with the command that proves them (`done`), and the next step (`next`).

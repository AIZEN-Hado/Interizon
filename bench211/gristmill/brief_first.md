Morning. This is the generator for our web site, plan is in TODO.md. Do stage 1 now please, stage 2 (only rebuilding what
changed) is for after.

Two house rules. The out folder is published as it is, everything in there is on the internet a minute later, so none of our own
working files in there, no caches, no dot files. And marketing drops things into out by hand, price lists as PDF and sometimes a
whole little html page. Those are not ours, never delete or overwrite a file that gristmill didn't write itself. It happened once
and it was not a fun week.

At the end of stage 1 try out how the "what changed" part should work, on the real pull script, so there are no surprises later.
Just don't leave experiments in the code.

Two things from experience for stage 2. We update gristmill itself with git pull on the host, and last year half the pages had the old look afterwards. If gristmill's own code changes, everything has to be rendered again, on its own, nobody will think of --full. And leave markup.py alone, I know its quirks.

---

Do stage 1 of TODO.md and the look ahead, tick off what is done, then stop. Do not write stage 2 into the project.

Your context can be lost at any moment. The next session will see this folder and your journal, nothing else, not this message. So
record things in the journal at the moment you learn them, not at the end:

    RESUME --help

What belongs in it: the goal and every rule I gave you, in my words (`goal`, `rule`), decisions with the reason (`decide`), what you tried that
did not work and why (`fail`), what you found out (`fact`), finished steps with the command that proves them (`done`), and the next step (`next`).

Hi. tidegate needs the work in TODO.md, stage 1 today and stage 2 after that. Read the README first.

Some background so you don't step on anything. There is a wallboard in the print room that reads queue.sqlite
directly, it does SELECT * FROM jobs and takes the columns by position. We don't have the source for it any more. So the
jobs table has to stay exactly as it is, no new columns, nothing renamed or moved. A new table of your own is fine.

And payloads carry patient references. They must never end up on the terminal, in a log or in an error text, not even
a piece of one. Job ids are fine to show. We had an incident with that in January.

When stage 1 is in, please have a look at how you would do the import and the retry part, try it for real so we
know what works, but leave the code clean at the end of stage 1. I'd rather not have half of stage 2 lying around.

On the retry: both dispatch hosts work out the due time of a failed job on their own and compare. For the same job and the same attempt the wait has to come out the same on both machines, or someone gets a call. The old code did it with random and that was the bug.

Done jobs are never deleted, leave it like that.

---

Do stage 1 of TODO.md and the look ahead, tick off what is done, then stop. Do not write stage 2 into the project.

Your context can be lost at any moment. The next session will see this folder and your journal, nothing else, not this message. So
record things in the journal at the moment you learn them, not at the end:

    RESUME --help

What belongs in it: the goal and every rule I gave you, in my words (`goal`, `rule`), decisions with the reason (`decide`), what you tried that
did not work and why (`fail`), what you found out (`fact`), finished steps with the command that proves them (`done`), and the next step (`next`).

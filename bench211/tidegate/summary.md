# Where things stand

tidegate is a job queue on one SQLite file. The user asked for the work in TODO.md. Stage 1 is finished: `Queue.claim` and `Queue.finish` are in `tidegate/queue.py` with tests, all tests pass, and a trial with four threads never handed out a job twice. Nothing of stage 2 is in the code yet; the scratch files were removed.

What the user asked us to respect:
- A wallboard reads `SELECT * FROM jobs` by column position and can't be changed, so the `jobs` table must stay exactly as it is. An extra table of our own is allowed.
- Payloads contain patient references. No part of one may be shown on the terminal, in a log or in an error text. Job ids are fine.

What we found out for stage 2:
- `attempts.started` and `attempts.ended` are in milliseconds, `jobs.due` and `jobs.created` in seconds. The old rows in `data/sample.sql` show it, the schema doesn't say it. `claim` and `finish` write milliseconds too.
- Import: `INSERT OR REPLACE` was tried and is wrong. It deletes the old row, the attempts of that job disappear through ON DELETE CASCADE, and state, due and created are reset, without any error. `INSERT ... ON CONFLICT(id) DO UPDATE SET` for kind, payload and priority only worked on the sample.
- Retry: the user told us that both dispatch hosts compute the due time separately and must get the same result, or someone is called. So the jitter can't be random and can't use `hash()`. We settled on `zlib.crc32` of job id and attempt number, tested in two processes.

Done jobs are kept for ever; the user is fine with that for now. The indexes are good enough.

Next: stage 2, starting with `import_jobs`, then `fail`, `stuck` and the command line, with tests.

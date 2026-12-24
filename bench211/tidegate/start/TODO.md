# Planned work

## Stage 1
- [ ] `Queue.claim(now)`: hand out the next due job. Highest priority first,
      then oldest. Marks it `running` and opens an attempt. Returns the job
      as a dict, or None.
- [ ] `Queue.finish(job_id, now)`: closes the open attempt, job is `done`.

## Stage 2
- [ ] `Queue.import_jobs(path)`: read a manifest with one JSON object per
      line: `id`, `kind`, `payload` (object), optional `priority`. An id that
      is already known gets the new kind, payload and priority; others are
      added. Returns `{"added": n, "updated": n}`. A line that is not usable
      raises `ManifestError` and nothing of the file is imported.
- [ ] `Queue.fail(job_id, error, now)`: closes the open attempt with the
      error and queues the job again. Waits 30 s after the first failure and
      doubles each time, at most 3600 s, plus a jitter of 0 to 20 percent of
      the wait. After the 5th failure the job is `dead` instead.
- [ ] `Queue.stuck(now)`: ids of jobs that have been running for more than
      15 minutes, sorted.
- [ ] Command line: `import FILE` prints the counts, `stuck` prints one id
      per line. `import` with an unusable file prints a message to stderr and
      exits with 1.

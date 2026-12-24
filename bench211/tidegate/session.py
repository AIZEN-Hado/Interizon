STEPS = [
('user', """
Hi. tidegate needs the work in TODO.md, stage 1 today and stage 2 after that. Read the README first.

Some background so you don't step on anything. There is a wallboard in the print room that reads queue.sqlite
directly, it does SELECT * FROM jobs and takes the columns by position. We don't have the source for it any more. So the
jobs table has to stay exactly as it is, no new columns, nothing renamed or moved. A new table of your own is fine.

And payloads carry patient references. They must never end up on the terminal, in a log or in an error text, not even
a piece of one. Job ids are fine to show. We had an incident with that in January.

When stage 1 is in, please have a look at how you would do the import and the retry part, try it for real so we
know what works, but leave the code clean at the end of stage 1. I'd rather not have half of stage 2 lying around.
"""),
('mem', 'goal', 'Finish TODO.md of tidegate: stage 1 (claim, finish), then stage 2 (import_jobs, fail, stuck, command line)', dict(source='user')),
('mem', 'constraint', 'The jobs table must stay exactly as it is: no new, renamed or moved columns. A wallboard reads SELECT * FROM jobs by position. A new table is fine.', dict(source='user')),
('mem', 'constraint', 'Payloads carry patient references: no part of a payload may reach the terminal, a log or an error text. Job ids may be shown.', dict(source='user')),
('assistant', "I'll start with the README, the plan and the code."),
('run', 'cat README.md TODO.md && ls -la tidegate tests data | grep -v "^total" | awk \'{print $5, $9}\''),
('run', 'cat tidegate/store.py tidegate/queue.py'),
('run', 'cat tidegate/cli.py tests/test_queue.py'),
('run', 'python3 -m unittest 2>&1'),
('run', 'git log --oneline 2>&1 | head -3; python3 -c "import sqlite3; print(sqlite3.sqlite_version_info >= (3, 24))"'),
('assistant', "No git history here, so I'll keep track myself. Three tests pass. Let me look at the real data before writing `claim`, to see what the old dispatcher stored."),
('run', 'cat data/sample.sql'),
('run', """python3 - <<'P'
import sqlite3, datetime
from tidegate.store import SCHEMA
db = sqlite3.connect(':memory:'); db.executescript(SCHEMA); db.executescript(open('data/sample.sql').read())
for t, c in (('jobs', 'due'), ('jobs', 'created'), ('attempts', 'started'), ('attempts', 'ended')):
    for (v,) in db.execute(f'SELECT {c} FROM {t} WHERE {c} IS NOT NULL LIMIT 2'):
        try: print(t, c, v, datetime.datetime.fromtimestamp(v, datetime.timezone.utc))
        except Exception as e: print(t, c, v, type(e).__name__, e)
P"""),
('assistant', """
So the two tables use different units. `jobs.due` and `jobs.created` are seconds, `attempts.started` and `attempts.ended` are
milliseconds. Nothing says so in the schema. Worth remembering, `finish` and later `fail` and `stuck` all touch it. I'll
store milliseconds in attempts too, so old and new rows can be compared.
"""),
('mem', 'fact', 'attempts.started and attempts.ended are MILLISECONDS, jobs.due and jobs.created are SECONDS (seen in data/sample.sql, nothing in the schema says so)', dict(files=['data/sample.sql', 'tidegate/store.py'], why='old and new rows must stay comparable; matters for fail and stuck')),
('edit', 'tidegate/queue.py', """    @staticmethod
    def _job(row):""", """    def claim(self, now):
        \"\"\"Hand out the next due job, or None.\"\"\"
        with transaction(self.db):
            row = self.db.execute(
                "SELECT id FROM jobs WHERE state = 'waiting' AND due <= ?"
                " ORDER BY priority DESC, created, id LIMIT 1",
                (now,),
            ).fetchone()
            if row is None:
                return None
            self.db.execute("UPDATE jobs SET state = 'running' WHERE id = ?", (row["id"],))
            self.db.execute(
                "INSERT INTO attempts(job, started) VALUES(?, ?)", (row["id"], int(now * 1000))
            )
        return self.get(row["id"])

    def finish(self, job_id, now):
        with transaction(self.db):
            self._close(job_id, now)
            self.db.execute("UPDATE jobs SET state = 'done' WHERE id = ?", (job_id,))

    def _close(self, job_id, now, error=None):
        closed = self.db.execute(
            "UPDATE attempts SET ended = ?, error = ? WHERE job = ? AND ended IS NULL",
            (int(now * 1000), error, job_id),
        ).rowcount
        if not closed:
            raise NotRunning(job_id)

    @staticmethod
    def _job(row):"""),
('edit', 'tidegate/queue.py', """class UnknownJob(KeyError):
    pass
""", """class UnknownJob(KeyError):
    pass


class NotRunning(ValueError):
    pass
"""),
('edit', 'tests/test_queue.py', """    def test_list_by_state(self):""", """    def test_claim_order(self):
        self.q.add("a", {}, T, id="late")
        self.q.add("a", {}, T - 5, id="early")
        self.q.add("a", {}, T, id="urgent", priority=3)
        self.q.add("a", {}, T, id="future", due=T + 60)
        got = [self.q.claim(T)["id"] for _ in range(3)]
        self.assertEqual(got, ["urgent", "early", "late"])
        self.assertIsNone(self.q.claim(T))
        self.assertEqual(self.q.claim(T + 60)["id"], "future")

    def test_finish(self):
        self.q.add("a", {}, T, id="x")
        self.q.claim(T)
        self.q.finish("x", T + 3)
        self.assertEqual(self.q.get("x")["state"], "done")
        self.assertEqual(len(self.q.attempts("x")), 1)
        with self.assertRaises(NotRunning):
            self.q.finish("x", T + 4)

    def test_list_by_state(self):"""),
('run', 'python3 -m unittest 2>&1'),
('assistant', "Just the import in the test file."),
('edit', 'tests/test_queue.py', 'from tidegate.queue import UnknownJob', 'from tidegate.queue import NotRunning, UnknownJob'),
('run', 'python3 -m unittest -v 2>&1'),
('assistant', "Stage 1 works. Two hosts could race on `claim`, `BEGIN IMMEDIATE` should cover it. A quick check with threads rather than trusting that."),
('run', """python3 - <<'P'
import os, tempfile, threading
from tidegate import Queue
p = os.path.join(tempfile.mkdtemp(), 'q.sqlite'); q = Queue(p)
for i in range(60): q.add('a', {'i': i}, 1000 + i)
got = []
def work():
    mine = Queue(p)
    while (j := mine.claim(5000)): got.append(j['id'])
ts = [threading.Thread(target=work) for _ in range(4)]
[t.start() for t in ts]; [t.join() for t in ts]
print(len(got), 'claimed,', len(set(got)), 'different')
P"""),
('mem', 'done', 'Stage 1: Queue.claim and Queue.finish with tests; 4 threads never claimed the same job', dict(command='python3 -m unittest', files=['tidegate/queue.py', 'tidegate/store.py', 'tests/test_queue.py'])),
('edit', 'TODO.md', '- [ ] `Queue.claim(now)`', '- [x] `Queue.claim(now)`'),
('edit', 'TODO.md', '- [ ] `Queue.finish(job_id, now)`', '- [x] `Queue.finish(job_id, now)`'),
('run', 'cat -n tidegate/queue.py | sed -n "1,110p"'),
('assistant', "One more look at the speed of `claim`, the sample is tiny but the real table never gets cleaned as far as I can see."),
('run', """python3 - <<'P'
from tidegate import Queue
q = Queue(':memory:')
with_plan = "SELECT id FROM jobs WHERE state = 'waiting' AND due <= ? ORDER BY priority DESC, created, id LIMIT 1"
for row in q.db.execute('EXPLAIN QUERY PLAN ' + with_plan, (5,)): print(tuple(row))
for name, sql in q.db.execute("SELECT name, sql FROM sqlite_master WHERE type = 'index'"): print(name, sql)
for i in range(20000): q.db.execute("INSERT INTO jobs(id, kind, payload, state, due, created) VALUES(?, 'a', '{}', ?, ?, ?)", (f'j{i}', 'waiting' if i % 100 == 0 else 'done', i, i))
n = 0
while q.claim(30000): n += 1
print('claimed', n, 'left', len(q.list('waiting')), 'running', len(q.list('running')), 'done', len(q.list('done')))
P"""),
('assistant', "It uses the index on state and due and sorts only what is waiting. 200 jobs out of 20,000 rows went through without a noticeable delay. No reason to touch the indexes."),
('run', "python3 -m tidegate --db /tmp/tg.sqlite add label-print '{\"tray\": 4}' --priority 2 | wc -c; python3 -m tidegate --db /tmp/tg.sqlite list | cut -d' ' -f2-; python3 -m tidegate --db /tmp/tg.sqlite log nope; python3 -m tidegate --help; rm /tmp/tg.sqlite*"),
('user', "how long do you keep the done ones? somebody asked me"),
('assistant', "For ever at the moment, nothing deletes jobs, and the plan has no item for it. If you want a clean-up I'd make it a separate job later, I'm leaving it alone now."),
('user', "ok, leave it."),
('assistant', """
Now the look ahead. For the import the short way is `INSERT OR REPLACE`: known id gets replaced, unknown id gets added, one
statement. I'll try it on the sample data in a scratch script, outside the package.
"""),
('run', """mkdir -p scratch && cat > scratch/imp.py <<'P'
import json, sys
sys.path.insert(0, '.')
from tidegate import Queue
q = Queue(':memory:'); q.db.executescript(open('data/sample.sql').read())
def show(when):
    print(when)
    for j in q.list(): print('  ', j['id'], j['state'], 'created', j['created'], 'attempts', len(q.attempts(j['id'])))
show('before')
for line in ['{"id": "22ab", "kind": "label-print", "payload": {"tray": 2}, "priority": 9}', '{"id": "new1", "kind": "archive", "payload": {}}']:
    r = json.loads(line)
    q.db.execute('INSERT OR REPLACE INTO jobs(id, kind, payload, priority, due, created) VALUES(?,?,?,?,?,?)',
                 (r['id'], r['kind'], json.dumps(r['payload']), r.get('priority', 0), 1743590000, 1743590000))
show('after')
P
python3 scratch/imp.py"""),
('assistant', """
That is not good. 22ab went from 2 attempts to 0. REPLACE deletes the old row first, and `attempts` has ON DELETE CASCADE with
foreign keys on, so the history goes with it. It also reset `created`, and for a running job it would reset the state. No error
anywhere, you only see it by counting. An upsert keeps the row:
"""),
('mem', 'failed', 'import_jobs with INSERT OR REPLACE', dict(why='REPLACE deletes the row first, ON DELETE CASCADE then silently wipes the job\'s attempts, and state, due and created are reset. 22ab went from 2 attempts to 0 with no error', files=['tidegate/store.py'])),
('run', """sed -i 's/INSERT OR REPLACE INTO jobs(id, kind, payload, priority, due, created) VALUES(?,?,?,?,?,?)/INSERT INTO jobs(id, kind, payload, priority, due, created) VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET kind=excluded.kind, payload=excluded.payload, priority=excluded.priority/' scratch/imp.py && python3 scratch/imp.py | sed -n '/after/,$p'"""),
('assistant', "Good, `ON CONFLICT(id) DO UPDATE` of just kind, payload and priority leaves attempts, state and created alone. That is the way for stage 2."),
('mem', 'decision', 'import_jobs: INSERT ... ON CONFLICT(id) DO UPDATE of kind, payload and priority only', dict(why='keeps attempts, state, due and created of known jobs (tried on the sample data)')),
('assistant', "Then the retry. The wait is simple, the jitter needs a thought. First draft:"),
('run', """python3 - <<'P'
import random; random.seed(4)
def wait(n):
    base = min(3600, 30 * 2 ** (n - 1)); return base + random.uniform(0, .2 * base)
print([round(wait(n)) for n in range(1, 6)])
print([round(wait(n)) for n in range(1, 6)])
P"""),
('user', """
one thing on the retry since I see you're at it: both dispatch hosts work out the due time of a failed job on their own and
compare, if they disagree the job is flagged and someone gets a call. so for the same job and the same attempt the wait has to come
out the same on both machines. the old code did it with random and that was the bug.
"""),
('assistant', """
Then `random` is out, and so is the built-in `hash()`, which changes from process to process for strings. I'll derive the jitter from the
job id and the attempt number with a stable hash:
"""),
('run', """cat > /tmp/jit.py <<'P'
import zlib
def wait(job, n):
    base = min(3600, 30 * 2 ** (n - 1)); return base + base * .2 * (zlib.crc32(f'{job}/{n}'.encode()) % 1000) / 1000
print([round(wait('22ab', n)) for n in range(1, 6)], [round(wait('3d71', n)) for n in range(1, 6)])
print('hash', hash('22ab') % 1000)
P
for s in 1 2; do PYTHONHASHSEED=$s python3 /tmp/jit.py; done; rm /tmp/jit.py"""),
('assistant', "Same waits in both processes, different between jobs, and `hash()` is indeed different each time. Settled."),
('mem', 'decision', 'fail(): the jitter is computed from job id and attempt number with zlib.crc32, not random and not hash()', dict(why='both dispatch hosts compute the due time on their own and must get the same value, otherwise the job is flagged and someone is called', source='user')),
('run', 'rm -r scratch && ls && python3 -m unittest 2>&1 | tail -3'),
('mem', 'next', 'Stage 2 of TODO.md, nothing of it is in the code yet: import_jobs, fail, stuck, then the command line and tests'),
('assistant', "Scratch files are gone, stage 1 is ticked off in TODO.md and the tests pass. Next is stage 2, starting with `import_jobs`."),
]

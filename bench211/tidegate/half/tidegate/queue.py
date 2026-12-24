"""The queue itself. Times are passed in as seconds since 1970."""
import hashlib
import json

from .store import connect, transaction


class UnknownJob(KeyError):
    pass


class NotRunning(ValueError):
    pass


class Queue:
    def __init__(self, path):
        self.db = connect(path)

    def close(self):
        self.db.close()

    def add(self, kind, payload, now, priority=0, due=None, id=None):
        """Put a job in the queue and return its id."""
        text = json.dumps(payload, sort_keys=True)
        if id is None:
            id = hashlib.sha1(f"{kind}|{text}|{now}".encode()).hexdigest()[:8]
        with transaction(self.db):
            self.db.execute(
                "INSERT INTO jobs(id, kind, payload, priority, due, created) VALUES(?,?,?,?,?,?)",
                (id, kind, text, priority, int(now if due is None else due), int(now)),
            )
        return id

    def get(self, job_id):
        row = self.db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if row is None:
            raise UnknownJob(job_id)
        return self._job(row)

    def list(self, state=None):
        rows = self.db.execute(
            "SELECT * FROM jobs WHERE ? IS NULL OR state = ? ORDER BY created, id", (state, state)
        )
        return [self._job(r) for r in rows]

    def attempts(self, job_id):
        self.get(job_id)
        rows = self.db.execute("SELECT * FROM attempts WHERE job = ? ORDER BY n", (job_id,))
        return [dict(r) for r in rows]

    def claim(self, now):
        """Hand out the next due job, or None."""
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
    def _job(row):
        job = dict(row)
        job["payload"] = json.loads(job["payload"])
        return job

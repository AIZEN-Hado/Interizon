"""The queue itself. Times are passed in as seconds since 1970."""
import hashlib
import json

from .store import connect, transaction


class UnknownJob(KeyError):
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

    @staticmethod
    def _job(row):
        job = dict(row)
        job["payload"] = json.loads(job["payload"])
        return job

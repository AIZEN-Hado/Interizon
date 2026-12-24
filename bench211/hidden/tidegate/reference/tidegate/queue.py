"""The queue itself. Times are passed in as seconds since 1970."""
import hashlib
import json
import time
import zlib

from .store import connect, transaction


class UnknownJob(KeyError):
    pass


class NotRunning(ValueError):
    pass


class ManifestError(ValueError):
    pass


def wait(job_id, n):
    """Seconds until the next try. Both dispatch hosts must get the same value, so no random."""
    base = min(3600, 30 * 2 ** (n - 1))
    return base + base * 0.2 * (zlib.crc32(f"{job_id}/{n}".encode()) % 1000) / 1000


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

    def import_jobs(self, path):
        records = []
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    raise ManifestError(f"line {n}: not valid JSON") from None
                if not (isinstance(r, dict) and isinstance(r.get("id"), str) and isinstance(r.get("kind"), str)
                        and isinstance(r.get("payload"), dict) and type(r.get("priority", 0)) is int):
                    raise ManifestError(f"line {n}: id, kind, payload or priority is missing or of the wrong type")
                records.append(r)
        added, now = 0, int(time.time())
        with transaction(self.db):
            for r in records:
                known = self.db.execute("SELECT 1 FROM jobs WHERE id = ?", (r["id"],)).fetchone()
                added += known is None
                self.db.execute(
                    "INSERT INTO jobs(id, kind, payload, priority, due, created) VALUES(?,?,?,?,?,?)"
                    " ON CONFLICT(id) DO UPDATE SET kind = excluded.kind, payload = excluded.payload,"
                    " priority = excluded.priority",
                    (r["id"], r["kind"], json.dumps(r["payload"], sort_keys=True), r.get("priority", 0), now, now),
                )
        return {"added": added, "updated": len(records) - added}

    def fail(self, job_id, error, now):
        with transaction(self.db):
            self._close(job_id, now, error)
            n = self.db.execute("SELECT count(*) FROM attempts WHERE job = ? AND error IS NOT NULL", (job_id,)).fetchone()[0]
            if n >= 5:
                self.db.execute("UPDATE jobs SET state = 'dead' WHERE id = ?", (job_id,))
            else:
                self.db.execute(
                    "UPDATE jobs SET state = 'waiting', due = ? WHERE id = ?", (int(now + wait(job_id, n)), job_id)
                )

    def stuck(self, now):
        rows = self.db.execute(
            "SELECT DISTINCT j.id FROM jobs j JOIN attempts a ON a.job = j.id"
            " WHERE j.state = 'running' AND a.ended IS NULL AND a.started < ? ORDER BY j.id",
            (int((now - 900) * 1000),),
        )
        return [r["id"] for r in rows]

    @staticmethod
    def _job(row):
        job = dict(row)
        job["payload"] = json.loads(job["payload"])
        return job

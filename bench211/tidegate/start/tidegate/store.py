"""Schema and connection handling."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
    id       TEXT PRIMARY KEY,
    kind     TEXT NOT NULL,
    payload  TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 0,
    state    TEXT NOT NULL DEFAULT 'waiting',
    due      INTEGER NOT NULL,
    created  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts(
    n        INTEGER PRIMARY KEY AUTOINCREMENT,
    job      TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    started  INTEGER NOT NULL,
    ended    INTEGER,
    error    TEXT
);
CREATE INDEX IF NOT EXISTS jobs_due ON jobs(state, due);
CREATE INDEX IF NOT EXISTS attempts_job ON attempts(job);
"""

STATES = ("waiting", "running", "done", "dead")


def connect(path):
    db = sqlite3.connect(path, timeout=20, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    return db


class transaction:
    """with transaction(db): ... takes the write lock at once, so that two
    hosts cannot both read a job as waiting."""

    def __init__(self, db):
        self.db = db

    def __enter__(self):
        self.db.execute("BEGIN IMMEDIATE")
        return self.db

    def __exit__(self, kind, error, trace):
        self.db.execute("ROLLBACK" if kind else "COMMIT")
        return False

"""Time-scoped, proof-carrying totals over explicitly closed evidence sets."""
from dataclasses import dataclass
import json
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS event(
    id INTEGER PRIMARY KEY, actor TEXT NOT NULL, scope TEXT NOT NULL,
    item TEXT NOT NULL, tick INTEGER NOT NULL, payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS event_slot ON event(actor,scope,item,tick,id,payload);
"""
PROJECTION = """
CREATE TABLE IF NOT EXISTS head(
    actor TEXT NOT NULL, scope TEXT NOT NULL, item TEXT NOT NULL,
    tick INTEGER NOT NULL, payload TEXT NOT NULL, ref INTEGER NOT NULL,
    conflict INTEGER NOT NULL,
    PRIMARY KEY(actor,scope,item)
) WITHOUT ROWID;
"""
ROLLUP = """
CREATE TABLE IF NOT EXISTS member(
    actor TEXT NOT NULL, scope TEXT NOT NULL, item TEXT NOT NULL,
    PRIMARY KEY(actor,scope,item)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS aggregate_state(
    actor TEXT NOT NULL, scope TEXT NOT NULL, value TEXT NOT NULL,
    blocked INTEGER NOT NULL, reason TEXT NOT NULL,
    PRIMARY KEY(actor,scope)
) WITHOUT ROWID;
"""
PROMOTE = """
INSERT INTO head(actor,scope,item,tick,payload,ref,conflict)
VALUES(?,?,?,?,?,?,0)
ON CONFLICT(actor,scope,item) DO UPDATE SET
    tick=excluded.tick,
    payload=CASE WHEN excluded.tick>head.tick THEN excluded.payload ELSE head.payload END,
    ref=CASE WHEN excluded.tick>head.tick THEN excluded.ref ELSE head.ref END,
    conflict=CASE WHEN excluded.tick>head.tick THEN 0
                  ELSE head.conflict OR head.payload<>excluded.payload END
WHERE excluded.tick>=head.tick
"""
HEAD = """SELECT tick,payload,ref,conflict FROM head
          WHERE actor=? AND scope=? AND item=?"""
HISTORY = """
SELECT e.tick,e.payload,e.id,
       EXISTS(SELECT 1 FROM event d WHERE (d.actor,d.scope,d.item,d.tick)=
                  (e.actor,e.scope,e.item,e.tick) AND d.id<=? AND d.payload<>e.payload)
FROM event e
WHERE e.actor=? AND e.scope=? AND e.item=? AND e.tick<=? AND e.id<=?
ORDER BY e.tick DESC,e.id ASC LIMIT 1
"""

@dataclass(frozen=True)
class Atom:
    tick: int
    payload: str
    ref: int
    conflict: bool

@dataclass(frozen=True)
class Proof:
    value: int | None
    reason: str
    refs: tuple[int,...] = ()

@dataclass(frozen=True)
class Receipt:
    actor: str
    scope: str
    known: int
    value: int | None
    reason: str


class ProofMemory:
    """An append journal, current-state projection and query-local proof workspace."""

    def __init__(self,path,*,project=True,rollup=False):
        if rollup and not project:
            raise ValueError("rollup needs a current projection")
        mode=int(project)+int(rollup)
        self.db=sqlite3.connect(path)
        # The store mode is fixed per file. This prevents an unprojected writer
        # from leaving future readers with a stale projection.
        with self.db:
            self.db.executescript(SCHEMA)
            self.db.execute("CREATE TABLE IF NOT EXISTS settings(mode INTEGER PRIMARY KEY)")
            self.db.execute("INSERT OR IGNORE INTO settings SELECT ? WHERE NOT EXISTS (SELECT 1 FROM settings)",
                            (mode,))
            if self.db.execute("SELECT mode FROM settings").fetchone()!=(mode,):
                self.db.close()
                raise ValueError("projection mode mismatch")
        if project:
            self.db.executescript(PROJECTION)
        if rollup:
            self.db.executescript(ROLLUP)
        self.project=project
        self.rollup=rollup

    def close(self):
        self.db.close()

    def append(self, events):
        """Write a batch atomically. Each event is actor, scope, item, tick, value.

        An empty item names the manifest. Values are integer cents or None.
        """
        with self.db:
            for actor,scope,item,tick,value in events:
                self._append(actor,scope,item,tick,value)

    def _append(self,actor,scope,item,tick,value):
        if any(not isinstance(s,str) or not s for s in (actor,scope)):
            raise ValueError("actor and scope must be nonempty strings")
        if type(tick) is not int or not isinstance(item,str):
            raise ValueError("invalid effective tick or item")
        if item=='':
            if (not isinstance(value,(list,tuple)) or
                    any(not isinstance(v,str) or not v for v in value)):
                raise ValueError("manifest must be a sequence of nonempty item keys")
            value=sorted(set(value))
        elif value is not None and (type(value) is not int or value<0):
            raise ValueError("expected nonnegative cents or a tombstone")
        payload=json.dumps(value,separators=(',',':'),ensure_ascii=False)
        ref=self.db.execute("INSERT INTO event(actor,scope,item,tick,payload) VALUES(?,?,?,?,?)",
                            (actor,scope,item,tick,payload)).lastrowid
        if self.project:
            tracked = self.rollup and item!='' and self.db.execute(
                "SELECT 1 FROM member WHERE actor=? AND scope=? AND item=?",
                (actor,scope,item)).fetchone() is not None
            old=self._read(actor,scope,item,None,None) if tracked else None
            changed=self.db.execute(PROMOTE,(actor,scope,item,tick,payload,ref)).rowcount
            if self.rollup and changed:
                if item=='':
                    self._rebuild(actor,scope)
                elif tracked:
                    self._adjust(actor,scope,item,old)

    @staticmethod
    def _contribution(atom):
        if atom is None or atom.conflict or atom.payload=='null':
            return 0,1
        return int(atom.payload),0

    def _rebuild(self,actor,scope):
        key=actor,scope
        self.db.execute("DELETE FROM member WHERE actor=? AND scope=?",key)
        manifest=self._read(*key,'',None,None)
        value=blocked=0
        reason='conflicting_manifest' if manifest.conflict else 'resolved'
        if not manifest.conflict:
            for item in json.loads(manifest.payload):
                self.db.execute("INSERT INTO member VALUES(?,?,?)",(*key,item))
                amount,missing=self._contribution(self._read(*key,item,None,None))
                value+=amount
                blocked+=missing
        self.db.execute("INSERT OR REPLACE INTO aggregate_state VALUES(?,?,?,?,?)",
                        (*key,str(value),blocked,reason))

    def _adjust(self,actor,scope,item,previous):
        key=actor,scope
        value,blocked=self.db.execute(
            "SELECT value,blocked FROM aggregate_state WHERE actor=? AND scope=?",key).fetchone()
        old_value,old_blocked=self._contribution(previous)
        new_value,new_blocked=self._contribution(self._read(*key,item,None,None))
        self.db.execute("UPDATE aggregate_state SET value=?,blocked=? WHERE actor=? AND scope=?",
                        (str(int(value)-old_value+new_value),blocked-old_blocked+new_blocked,*key))

    def receipt(self,actor,scope):
        """Return an aggregate with a replay watermark, independent of operand count."""
        if not self.rollup:
            raise ValueError("receipt needs the maintained aggregate")
        row=self.db.execute("""
            SELECT mark.known,state.value,state.blocked,state.reason
            FROM (SELECT coalesce(max(id),0) AS known FROM event) mark
            LEFT JOIN aggregate_state state ON state.actor=? AND state.scope=?
            """,(actor,scope)).fetchone()
        known,value,blocked,reason=row
        if reason is None:
            return Receipt(actor,scope,known,None,'open_scope')
        if reason!='resolved':
            return Receipt(actor,scope,known,None,reason)
        if blocked:
            return Receipt(actor,scope,known,None,'unresolved_operand')
        return Receipt(actor,scope,known,int(value),'resolved')

    def expand(self,receipt):
        """Replay a receipt at its ingestion watermark to obtain exact sources."""
        proof=self.total(receipt.actor,receipt.scope,known=receipt.known)
        reason=proof.reason
        if reason in ('missing_operand','conflicting_operand'):
            reason='unresolved_operand'
        if (proof.value,reason)!=(receipt.value,receipt.reason):
            raise ValueError("receipt does not match this journal")
        return proof

    def _read(self,actor,scope,item,effective,known):
        if effective is None and known is None and self.project:
            row=self.db.execute(HEAD,(actor,scope,item)).fetchone()
        else:
            limit=(1<<63)-1
            cutoff=limit if effective is None else effective
            watermark=limit if known is None else known
            row=self.db.execute(HISTORY,(watermark,actor,scope,item,cutoff,watermark)).fetchone()
        return None if row is None else Atom(*row)

    def total(self,actor,scope,*,effective=None,known=None):
        """Return a closed-set sum or abstain, with resolved witness IDs."""
        self.db.execute("BEGIN")
        try:
            seal=self._read(actor,scope,'',effective,known)
            if seal is None:
                return Proof(None,'open_scope')
            if seal.conflict:
                return Proof(None,'conflicting_manifest')
            refs=[seal.ref]
            amount=0
            for item in json.loads(seal.payload):
                atom=self._read(actor,scope,item,effective,known)
                if atom is None:
                    return Proof(None,'missing_operand')
                if atom.conflict:
                    return Proof(None,'conflicting_operand')
                if atom.payload=='null':
                    return Proof(None,'missing_operand')
                amount+=json.loads(atom.payload)
                refs.append(atom.ref)
            return Proof(amount,'resolved',tuple(refs))
        finally:
            self.db.rollback()

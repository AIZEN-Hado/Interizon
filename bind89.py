"""Bind a dedicated selector against a dated view and validate on commit."""
from dataclasses import dataclass
from qualify88 import indexed
from snapshot84 import submit,watermark

@dataclass(frozen=True)
class Selection:
    actor: str
    time: int
    query: str
    ref: tuple[int,int]
    target: str
    sign: int
    revision: int | None
    observed: int

def select(db,actor,time,query):
    db.db.execute('BEGIN')
    try:
        head=db.db.execute('SELECT max(id) FROM journal').fetchone()[0]
        if head is None:
            return None
        hit=indexed(db,actor,time,head,query)
        if hit is None:
            return None
        history=db.clarification_history(actor,*hit.ref,time,head)
        revision=history[-1][0] if history else None
        return Selection(actor,time,query,hit.ref,hit.target,hit.sign,revision,
                         watermark(db,actor,time,*hit.ref))
    finally:
        db.db.rollback()

def commit(db,selection,decision,raw,source,*,recheck=True):
    def guard(head):
        hit=indexed(db,selection.actor,selection.time,head,selection.query)
        return hit is not None and hit.ref==selection.ref
    return submit(db,selection.actor,selection.time,*selection.ref,selection.target,
                  selection.sign,decision,selection.revision,selection.observed,
                  raw=raw,source=source,validate_selection=guard if recheck else None)

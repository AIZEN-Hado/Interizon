"""Bounded reads using a fixed SQLite lookup join order."""
import json,tempfile
from pathlib import Path
from batch111 import Batched
from clarify82 import Clarified
from reader109 import compare

class Ordered(Batched):
    revision_join="clarification r INDEXED BY clarification_ref CROSS JOIN journal a ON a.id=r.event"

def plan(db,reader):
    rows=db.db.execute(f"""EXPLAIN QUERY PLAN SELECT r.ref,r.lo,r.event,r.decision
             FROM {reader.revision_join} WHERE r.ref IN (1,2,3,4,5,6,7,8)
             AND a.actor=? AND a.t<=? AND a.id<=?
             AND NOT EXISTS (SELECT 1 FROM journal w
                             WHERE w.retract=a.id AND w.t<=? AND w.id<=?)
             ORDER BY a.t DESC,a.id DESC""",('Ada',10,20,10,20))
    return [row[-1] for row in rows]

def run():
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        db=Clarified(root/'plan.db')
        plans={reader.__name__:plan(db,reader) for reader in (Batched,Ordered)}
        db.db.close()
        rows={layout:[compare(root/f'{layout}-{n}-{seed}.db',layout,seed,Ordered,n)
                      for seed,n in ((11207,2400),(11213,4800),(11239,4800))]
              for layout in ('sparse','shared','revised','all_pending')}
        return {'plans':plans,'timings':rows}
if __name__=='__main__':
    print(json.dumps(run(),indent=2))

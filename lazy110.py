"""Resolve optional clarification joins as the journal reader consumes claims."""
import json,tempfile
from pathlib import Path
from clarify82 import Clarified
from reader109 import compare,SEEDS,SIZE,fixture

class Lazy(Clarified):
    def _evidence_rows(self,actor,target,time,known):
        args=dict(actor=actor,target=target,time=time,known=known)
        rows=self.db.execute("""SELECT m.event,m.lo,m.sign,m.kind
             FROM mention m JOIN journal j ON j.id=m.event
             WHERE j.actor=:actor AND m.target=:target AND j.t<=:time AND j.id<=:known
             AND NOT EXISTS (SELECT 1 FROM journal w
                             WHERE w.retract=j.id AND w.t<=:time AND w.id<=:known)
             ORDER BY j.t DESC,j.id DESC,m.lo DESC""",args)
        for event,lo,sign,kind in rows:
            revision=None
            if kind=='pending':
                revision=self.db.execute("""SELECT r.event,r.decision FROM clarification r
                     JOIN journal a ON a.id=r.event WHERE r.ref=:event AND r.lo=:lo
                     AND a.actor=:actor AND a.t<=:time AND a.id<=:known
                     AND NOT EXISTS (SELECT 1 FROM journal w
                                     WHERE w.retract=a.id AND w.t<=:time AND w.id<=:known)
                     ORDER BY a.t DESC,a.id DESC LIMIT 1""",
                     dict(args,event=event,lo=lo)).fetchone()
            yield event,lo,sign,kind,*(revision or (None,None))

def run():
    with tempfile.TemporaryDirectory() as folder:
        return {layout:[compare(Path(folder)/f'{layout}-{seed}.db',layout,seed,reader=Lazy)
                        for seed in SEEDS] for layout in ('sparse','shared','revised','all_pending')}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

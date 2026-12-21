"""Read clarifications in bounded batches while preserving both time cutoffs."""
import json,tempfile
from itertools import islice
from pathlib import Path
from clarify82 import Clarified
from reader109 import compare,SEEDS

class Batched(Clarified):
    batch_size=32
    revision_join="clarification r JOIN journal a ON a.id=r.event"

    def _evidence_rows(self,actor,target,time,known):
        args=dict(actor=actor,target=target,time=time,known=known)
        rows=self.db.execute("""SELECT m.event,m.lo,m.sign,m.kind
             FROM mention m JOIN journal j ON j.id=m.event
             WHERE j.actor=:actor AND m.target=:target AND j.t<=:time AND j.id<=:known
             AND NOT EXISTS (SELECT 1 FROM journal w
                             WHERE w.retract=j.id AND w.t<=:time AND w.id<=:known)
             ORDER BY j.t DESC,j.id DESC,m.lo DESC""",args)
        while batch:=list(islice(rows,self.batch_size)):
            wanted={(event,lo) for event,lo,_,kind in batch if kind=='pending'}
            versions={}
            if wanted:
                ids=sorted({event for event,_ in wanted})
                bind={f'id{i}':event for i,event in enumerate(ids)}
                params=','.join(':'+k for k in bind)
                found=self.db.execute(f"""SELECT r.ref,r.lo,r.event,r.decision
                     FROM {self.revision_join}
                     WHERE r.ref IN ({params}) AND a.actor=:actor AND a.t<=:time AND a.id<=:known
                     AND NOT EXISTS (SELECT 1 FROM journal w
                                     WHERE w.retract=a.id AND w.t<=:time AND w.id<=:known)
                     ORDER BY a.t DESC,a.id DESC""",dict(args,**bind))
                for event,lo,revision,decision in found:
                    if (event,lo) in wanted:
                        versions.setdefault((event,lo),(revision,decision))
            for event,lo,sign,kind in batch:
                yield event,lo,sign,kind,*versions.get((event,lo),(None,None))

class Batch8(Batched):
    batch_size=8

def run():
    with tempfile.TemporaryDirectory() as d:
        return {reader.__name__:{layout:[compare(Path(d)/f'{reader.__name__}-{layout}-{seed}.db',
                                                  layout,seed,reader,n)
                                 for seed,n in [(s,2400) for s in SEEDS]+[(11117,4800),(11131,4800)]]
                                 for layout in ('sparse','shared','revised','all_pending')}
                for reader in (Batch8,Batched)}
if __name__=='__main__':
    print(json.dumps(run(),indent=2))

"""Alternate reader that joins exact target mentions before selecting revisions."""
import json,random,tempfile
from pathlib import Path
from time import perf_counter
from clarify82 import Clarified

class TargetFirst(Clarified):
    def _evidence_rows(self,actor,target,time,known):
        return self.db.execute("""SELECT m.event,m.lo,m.sign,m.kind,c.event,c.decision
          FROM mention m JOIN journal j ON j.id=m.event
          LEFT JOIN clarification c ON c.event=(
              SELECT r.event FROM clarification r JOIN journal a ON a.id=r.event
              WHERE r.ref=m.event AND r.lo=m.lo AND a.actor=:actor
              AND a.t<=:time AND a.id<=:known
              AND NOT EXISTS (SELECT 1 FROM journal w
                              WHERE w.retract=a.id AND w.t<=:time AND w.id<=:known)
              ORDER BY a.t DESC,a.id DESC LIMIT 1)
          WHERE m.target=:target AND j.actor=:actor AND j.t<=:time AND j.id<=:known
          AND NOT EXISTS (SELECT 1 FROM journal w
                          WHERE w.retract=j.id AND w.t<=:time AND w.id<=:known)
          ORDER BY j.t DESC,j.id DESC,m.lo DESC""",
          dict(actor=actor,target=target,time=time,known=known))

def scenario(path,size,seed):
    rng=random.Random(seed)
    db=Clarified(path)
    first=db.write('Ada',1,'I hate tea.')
    prior=db.write('Ada',4,'Maybe I like tea.')
    yes=db.clarify('Ada',10,prior,13,'tea',1,'confirm')
    no=db.clarify('Ada',12,prior,13,'tea',1,'reject')
    unlink=db.write('Ada',13,'undo',no)
    second=db.write('Ada',11,'Maybe I hate tea.')
    drop=db.write('Ada',15,'undo',prior)
    db.write('Ben',10,'I like tea.')
    for i in range(size):
        db.write('Ada',rng.randrange(20),f'Maybe I like item{i}.')
    db.db.close()
    probes=[('Ada','tea',t,h) for t in range(20)
            for h in (first,prior,yes,no,unlink,second,drop,drop+size)]
    probes.extend(('Ada',f'item{i}',t,drop+size) for i in range(min(size,120))
                  for t in (5,15))
    probes.extend([('Ben','tea',19,drop+size),('Ada','unknown',19,drop+size)])
    out=[]
    for reader in (Clarified,TargetFirst):
        db=reader(path)
        start=perf_counter()
        states=[db.view(*probe) for probe in probes]
        wall=perf_counter()-start
        db.db.close()
        out.append((states,wall))
    assert out[0][0]==out[1][0]
    return dict(probes=len(probes),bytes=path.stat().st_size,
                baseline_s=round(out[0][1],6),target_first_s=round(out[1][1],6))

def run():
    with tempfile.TemporaryDirectory() as d:
        return {str(size):[scenario(Path(d)/f'{size}-{seed}.db',size,seed)
                          for seed in (10811,10861)] for size in (1000,5000)}
if __name__=='__main__':
    print(json.dumps(run(),indent=2))

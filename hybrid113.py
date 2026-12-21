"""Select a reader from visible revision metadata, with identical answers."""
import json,tempfile
from pathlib import Path
from clarify82 import Clarified
from ordered112 import Ordered
from reader109 import compare,fixture

class Hybrid(Ordered):
    def _evidence_rows(self,actor,target,time,known):
        has_revision=self.db.execute("""SELECT 1 FROM clarification r
             CROSS JOIN mention m ON m.event=r.ref AND m.lo=r.lo
             CROSS JOIN journal a ON a.id=r.event
             WHERE m.target=? AND a.actor=? AND a.t<=? AND a.id<=? LIMIT 1""",
             (target,actor,time,known)).fetchone()
        if has_revision:
            return super()._evidence_rows(actor,target,time,known)
        return Clarified._evidence_rows(self,actor,target,time,known)

def run():
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        results={}
        for reader in (Ordered,Hybrid):
            results[reader.__name__]={layout:[compare(root/f'{reader.__name__}-{layout}-{seed}.db',
                                                      layout,seed,reader,3600)
                                             for seed in (11311,11321,11351)]
                                      for layout in ('revised','all_pending')}
        db=Hybrid(root/'cross.db')
        probes=fixture(db,'all_pending',11391,1800)
        for i in range(512):
            r=db.write('Ben',i%30,'Maybe I like tea.')
            db.clarify('Ben',42,r,13,'tea',1,'confirm')
        db.db.close()
        base=Clarified(root/'cross.db')
        other=Hybrid(root/'cross.db')
        head=base.db.execute('select max(id) from journal').fetchone()[0]
        queries=[(a,'tea',t,head) for a in ('Ada','Ben') for t in range(45)]+probes
        assert all(base.view(*q)==other.view(*q) for q in queries)
        base.db.close()
        other.db.close()
        results['cross_actor_probes']=len(queries)
        return results
if __name__=='__main__':
    print(json.dumps(run(),indent=2))

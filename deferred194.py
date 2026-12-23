"""Per-origin attestation resolution under effective and ingestion cutoffs."""
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from deferred193 import Ledger,resolve_visible

SEEDS=(19409,19433,19459)
QUORUM_SQL="""
WITH proposals AS (
    SELECT id,effective,value FROM journal WHERE actor=:actor AND slot=:slot
      AND kind='propose' AND id<=:known AND effective<=:effective
),
relevant AS (
    SELECT e.target,e.origin,e.effective,e.kind
    FROM journal e JOIN proposals p ON p.id=e.target
    WHERE e.id<=:known AND e.effective<=:effective
),
latest AS (
    SELECT target,origin,MAX(effective) AS tick FROM relevant GROUP BY target,origin
),
subvotes AS (
    SELECT l.target,l.origin,COUNT(DISTINCT e.kind) AS variants,MIN(e.kind) AS kind
    FROM latest l JOIN relevant e ON l.target=e.target AND l.origin=e.origin AND l.tick=e.effective
    GROUP BY l.target,l.origin
)
SELECT p.id,p.effective,p.value,
       SUM(CASE WHEN s.variants=1 AND s.kind='confirm' THEN 1 ELSE 0 END),
       MAX(CASE WHEN s.variants=1 AND s.kind='reject' THEN 1 ELSE 0 END)
FROM proposals p LEFT JOIN subvotes s ON s.target=p.id
GROUP BY p.id ORDER BY p.effective DESC,p.id
"""

class VersionedLedger(Ledger):
    def append_vote(self,actor,claim,tick,origin,kind):
        if kind in ('confirm','reject'):
            return self.attest(actor,claim,tick,origin,kind)
        if kind!='withdraw' or not origin:
            raise ValueError('unsupported vote')
        with self.db:
            row=self.db.execute('SELECT actor,slot,effective FROM journal WHERE id=? AND kind=?',
                                (claim,'propose')).fetchone()
            if row is None or row[0]!=actor or tick<row[2]:
                raise ValueError('wrong claim lineage or clock')
            return self.db.execute("""INSERT INTO journal(actor,slot,effective,kind,target,origin)
                                VALUES(?,?,?,'withdraw',?,?)""",
                                (actor,row[1],tick,claim,origin)).lastrowid

    def latest(self,actor,slot,tick,known):
        result=self.db.execute(QUORUM_SQL,dict(actor=actor,slot=slot,
                                               effective=tick,known=known)).fetchall()
        return resolve_visible([row for row in result if not row[4]],'pending')

def trial(seed,dbfile):
    db=VersionedLedger(dbfile)
    rng=random.Random(seed)
    queries=[]
    for i in range(40):
        actor='owner'
        slot=f'type-{i}'
        event=db.propose(actor,slot,1,1)
        db.append_vote(actor,event,1,'base-source','confirm')
        db.append_vote(actor,event,1,'base-alternate','confirm')
        target=db.propose(actor,slot,4,-1)
        root1,root2,third=rng.sample(['r1','r2','r3','r4'],3)
        db.append_vote(actor,target,4,root1,'confirm')
        initial=db.append_vote(actor,target,5,root2,'confirm')
        queries.append((slot,5,initial,'negative','base'))
        revoked=db.append_vote(actor,target,6,root2,'withdraw')
        queries += [(slot,6,revoked,'pending','withdrawn'),
                    (slot,6,initial,'negative','earlier_known'),
                    (slot,5,revoked,'negative','earlier_time')]
        late=db.append_vote(actor,target,5,root2,'confirm')
        queries.append((slot,7,late,'pending','late_old_vote'))
        if i%2:
            same=db.append_vote(actor,target,6,root2,'confirm')
            queries.append((slot,7,same,'pending','equal_time_conflict'))
        back=db.append_vote(actor,target,7,root2,'confirm')
        queries.append((slot,7,back,'negative','restored'))
        rejecting=db.append_vote(actor,target,8,third,'reject')
        queries.append((slot,8,rejecting,'positive','explicit_rejection'))
        lifted=db.append_vote(actor,target,9,third,'withdraw')
        queries.append((slot,9,lifted,'negative','lifted_rejection'))
    db.db.close()
    db=VersionedLedger(dbfile)
    rng.shuffle(queries)
    totals={}
    for slot,tick,known,expected,kind in queries:
        rows={'append_only_votes':db.read('owner',slot,tick,known,'pending'),
              'latest_per_origin':db.latest('owner',slot,tick,known)}
        for arm,result in rows.items():
            totals.setdefault(arm,{}).setdefault(kind,Counter()).update(
                n=1,exact=result==expected,unsafe=result!=expected and result in ('positive','negative'))
        assert rows['latest_per_origin']==expected
    db.db.close()
    return totals

def run():
    with TemporaryDirectory() as location:
        return {seed:trial(seed,Path(location)/str(seed)) for seed in SEEDS}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

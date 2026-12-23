"""Persistent staged claims with origin-deduplicated delayed attestations."""
from collections import Counter
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import random

SEEDS=(19313,19331,19351)
SCHEMA="""
CREATE TABLE IF NOT EXISTS journal(
    id INTEGER PRIMARY KEY, actor TEXT NOT NULL, slot TEXT NOT NULL,
    effective INTEGER NOT NULL, kind TEXT NOT NULL, value INTEGER,
    target INTEGER REFERENCES journal(id), origin TEXT
);
CREATE INDEX IF NOT EXISTS proposals ON journal(actor,slot,kind,effective,id);
CREATE INDEX IF NOT EXISTS attestations ON journal(target,effective,id);
"""
VISIBLE="""
SELECT c.id,c.effective,c.value,
       COUNT(DISTINCT CASE WHEN e.kind='confirm' THEN e.origin END) AS roots,
       MAX(CASE WHEN e.kind='reject' THEN 1 ELSE 0 END) AS rejected
FROM journal c LEFT JOIN journal e
    ON e.target=c.id AND e.effective<=:effective AND e.id<=:known
WHERE c.actor=:actor AND c.slot=:slot AND c.kind='propose'
    AND c.effective<=:effective AND c.id<=:known
GROUP BY c.id ORDER BY c.effective DESC,c.id
"""

class Ledger:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript(SCHEMA)

    def propose(self,actor,slot,tick,value):
        if value not in (-1,1):
            raise ValueError('expected a signed claim')
        with self.db:
            return self.db.execute("""INSERT INTO journal(actor,slot,effective,kind,value)
                    VALUES(?,?,?,'propose',?)""",(actor,slot,tick,value)).lastrowid

    def attest(self,actor,claim,effective,origin,kind='confirm'):
        if kind not in ('confirm','reject') or not origin:
            raise ValueError('invalid attestation')
        with self.db:
            row=self.db.execute("""SELECT actor,slot,effective FROM journal
                 WHERE id=? AND kind='propose'""",(claim,)).fetchone()
            if row is None or row[0]!=actor or effective<row[2]:
                raise ValueError('wrong claim lineage or clock')
            return self.db.execute("""INSERT INTO journal(actor,slot,effective,kind,target,origin)
                    VALUES(?,?,?,?,?,?)""",(actor,row[1],effective,kind,claim,origin)).lastrowid

    def read(self,actor,slot,effective,known,mode):
        visible=[r for r in self.db.execute(VISIBLE,dict(
            actor=actor,slot=slot,effective=effective,known=known)) if not r[4]]
        return resolve_visible(visible,mode)

def resolve_visible(visible,mode):
    if mode!='pending':
        minimum={'eager':0,'one':1,'fallback':2}[mode]
        visible=[r for r in visible if r[3]>=minimum]
    if not visible:
        return 'unknown'
    epoch=visible[0][1]
    present=[r for r in visible if r[1]==epoch]
    certified={r[2] for r in present if mode!='pending' or r[3]>=2}
    if len(certified)>1:
        return 'conflict'
    if mode=='pending' and any(r[2] not in certified for r in present):
        return 'pending'
    return 'positive' if certified=={1} else 'negative'

def workload(seed,path):
    rng=random.Random(seed)
    store=Ledger(path)
    queries=[]
    for i in range(30):
        slot=f'preference-{i}'
        actor='a'
        base=store.propose(actor,slot,1,1)
        store.attest(actor,base,1,'primary')
        established=store.attest(actor,base,1,'secondary')
        queries.append((slot,1,established,'positive','base'))
        new=store.propose(actor,slot,4,-1)
        queries.append((slot,8,new,'pending','proposed'))
        store.attest(actor,new,4,'one-root')
        repeated=store.attest(actor,new,5,'one-root')
        queries.append((slot,8,repeated,'pending','duplicate'))
        accepted=store.attest(actor,new,7,'independent')
        queries += [(slot,6,accepted,'pending','effective_delay'),
                    (slot,8,accepted,'negative','confirmed')]
        if i%3==0:
            reverted=store.attest(actor,new,8,'review','reject')
            queries += [(slot,7,reverted,'negative','future_rejection'),
                        (slot,8,reverted,'positive','rejected')]
        if i%3==1:
            contrary=store.propose(actor,slot,4,1)
            first=store.attest(actor,contrary,5,'other-root')
            queries.append((slot,8,first,'pending','incomplete_conflict'))
            tied=store.attest(actor,contrary,6,'another-root')
            queries.append((slot,8,tied,'conflict','verified_conflict'))
        if i%3==2:
            late=store.propose(actor,slot,2,1)
            store.attest(actor,late,2,'source-a')
            newest=store.attest(actor,late,4,'source-b')
            queries.append((slot,8,newest,'negative','late_old'))
        try:
            store.attest('b',new,8,'other')
        except ValueError:
            pass
        else:
            raise AssertionError('other actor confirmed claim')
    store.db.close()
    store=Ledger(path)
    rnd=list(queries)
    rng.shuffle(rnd)
    out={}
    for slot,t,k,truth,kind in rnd:
        for arm in ('eager','one','fallback','pending'):
            actual=store.read('a',slot,t,k,arm)
            stat=out.setdefault(arm,{}).setdefault(kind,Counter())
            stat.update(n=1,exact=actual==truth,
                        wrong_claim=actual in ('positive','negative') and actual!=truth,
                        false_conflict=actual=='conflict' and truth!='conflict')
            if arm=='pending':
                assert actual==truth
    store.db.close()
    return out

def run():
    with TemporaryDirectory() as folder:
        return {seed:workload(seed,Path(folder)/str(seed)) for seed in SEEDS}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

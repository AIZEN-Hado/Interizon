"""Compare maximal-scope traversal against one batched SQLite reducer."""
from collections import Counter
import json
from pathlib import Path
import random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from exceptions164 import Decision
from exceptions165 import sparse
from proof_memory import ProofMemory

SEEDS=(16609,16633,16657)
ORDERS=('agreement','conflict','override')
QUERY="""
WITH local AS (
    SELECT CAST(scope AS INTEGER) AS mask,tick,id,payload
    FROM event
    WHERE actor=:role AND item=:relation AND tick<=:effective AND id<=:known
      AND (CAST(scope AS INTEGER)&:context)=CAST(scope AS INTEGER)
),
last AS (SELECT mask,max(tick) AS tick FROM local GROUP BY mask),
merged AS (
    SELECT a.mask,min(a.id) AS ref,min(a.payload) AS value,min(a.payload)<>max(a.payload) AS conflict
    FROM local a JOIN last b ON a.mask=b.mask AND a.tick=b.tick
    GROUP BY a.mask
),
active AS (SELECT * FROM merged WHERE conflict OR value<>'null')
SELECT a.ref,a.value,a.conflict
FROM active a WHERE NOT EXISTS (
    SELECT 1 FROM active b WHERE b.mask<>a.mask AND (a.mask&b.mask)=a.mask
)
"""

def sql(memory,role,relation,context,effective,known):
    rows=memory.db.execute(QUERY,dict(role=role,relation=relation,
                           context=context,effective=effective,known=known)).fetchall()
    if not rows:
        return Decision(None,'absent')
    values={v for _,v,_ in rows}
    if len(values)!=1 or any(c for _,_,c in rows):
        return Decision(None,'conflict')
    return Decision(int(next(iter(values))),'resolved',tuple(sorted(i for i,_,_ in rows)))

def bench(seed,root):
    randomizer=random.Random(seed)
    database=ProofMemory(root/f'{seed}.db')
    database.db.execute('CREATE INDEX by_predicate ON event(actor,item,scope,tick,id)')
    outcomes={}
    try:
        for mode in ORDERS:
            for i in range(26):
                tag=f'{mode}-{i}'
                bits=randomizer.sample(range(16),12)
                ctx=sum(1<<j for j in bits)
                assigned={0:5}
                while len(assigned)<96:
                    mask=sum(1<<j for j in randomizer.sample(range(16),randomizer.randint(1,7)))
                    assigned[mask]=5 if mode=='agreement' else randomizer.randrange(1,8)
                rows=[('owner',str(mask),tag,tick,val) for mask,val in assigned.items()
                      for tick in (1,4,8)]
                if mode=='override':
                    rows.append(('owner',str(ctx),tag,2,88))
                randomizer.shuffle(rows)
                database.append(rows)
                known=database.db.execute('SELECT max(id) FROM event').fetchone()[0]
                args=('owner',tag,ctx,7,known)
                controls={'batch':lambda:sql(database,*args),
                          'frontier':lambda:sparse(database,*args,True)[0]}
                check=None
                stats=outcomes.setdefault(mode,dict(reasons=Counter(),raw={'batch':[],'frontier':[]}))
                for name in (('batch','frontier') if i%2 else ('frontier','batch')):
                    results=[]
                    for _ in range(3):
                        start=perf_counter_ns()
                        result=controls[name]()
                        stats['raw'][name].append(perf_counter_ns()-start)
                        results.append(result)
                    assert results[0]==results[1]==results[2]
                    if check is not None:
                        assert result==check
                    check=result
                stats['reasons'][check.state]+=1
                if mode=='override':
                    assert check.value==88
                if mode=='agreement':
                    assert check.value==5
        return {m:dict(answers=dict(v['reasons']),
                       median_us={k:round(median(ns)/1000,3) for k,ns in v['raw'].items()})
                for m,v in outcomes.items()}
    finally:
        database.close()

def run():
    with TemporaryDirectory() as root:
        return {seed:bench(seed,Path(root)) for seed in SEEDS}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

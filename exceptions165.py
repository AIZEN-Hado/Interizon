"""Sparse maximal-scope planning with a measured exhaustive-q bound."""
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from exceptions164 import Decision,project
from proof_memory import ProofMemory

SEEDS=(16517,16539,16573)
FEATURES=16
SCOPES=180
QUERIES=30

def sparse(memory,role,relation,context,tick,known,prune):
    found=[]
    checks=0
    memory.db.execute('BEGIN')
    try:
        available=[int(r[0]) for r in memory.db.execute("""
            SELECT DISTINCT scope FROM event
            WHERE actor=? AND item=? AND id<=? AND tick<=?
              AND (CAST(scope AS INTEGER)&?)=CAST(scope AS INTEGER)
        """,(role,relation,known,tick,context))]
        for m in sorted(available,key=lambda m:(-m.bit_count(),m)):
            if prune and any(m&w==m for w,_ in found):
                continue
            checks+=1
            a=memory._read(role,str(m),relation,tick,known)
            if a is not None and (a.conflict or a.payload!='null'):
                found.append((m,a))
    finally:
        memory.db.rollback()
    if not prune:
        found=[(m,a) for m,a in found if not any(w!=m and m&w==m for w,_ in found)]
    if not found:
        return Decision(None,'absent'),checks
    values={a.payload for _,a in found}
    if len(values)!=1 or any(a.conflict for _,a in found):
        return Decision(None,'conflict'),checks
    val=int(next(iter(values)))
    return Decision(val,'resolved',tuple(sorted(a.ref for _,a in found))),checks

def bench(seed,path):
    rng=random.Random(seed)
    masks={0}
    while len(masks)<SCOPES:
        masks.add(sum(1<<j for j in rng.sample(range(FEATURES),rng.randint(1,7))))
    rows=[('agent',str(m),'policy',rng.randint(1,10),rng.choice((None,1,2,3)))
          for m in sorted(masks) for _ in range(rng.randint(2,5))]
    rng.shuffle(rows)
    memory=ProofMemory(path)
    memory.db.execute('CREATE INDEX by_predicate ON event(actor,item,scope,tick,id)')
    memory.append(rows)
    memory.close()
    counts={}
    memory=ProofMemory(path)
    try:
        for width in (4,10,13):
            for _ in range(QUERIES):
                ctx=sum(1<<j for j in rng.sample(range(FEATURES),width))
                t=rng.randint(4,10)
                known=rng.randint(len(rows)//3,len(rows))
                args=('agent','policy',ctx,t,known)
                oracle=project(memory,*args,'partial')
                control,c=sparse(memory,*args,False)
                fast,d=sparse(memory,*args,True)
                assert oracle==control==fast and d<=c
                counts.setdefault(width,Counter()).update(
                    n=1,brute_reads=1<<width,indexed_reads=c,frontier_reads=d,
                    resolved=fast.value is not None,unresolved=fast.state=='conflict')
    finally:
        memory.close()
    return counts

def run():
    with TemporaryDirectory() as folder:
        return {seed:bench(seed,Path(folder)/str(seed)) for seed in SEEDS}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

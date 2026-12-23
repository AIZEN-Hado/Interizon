"""Bitemporal scoped rules with partial-order override and source references."""
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from proof_memory import ProofMemory

SEEDS=(16411,16427,16453,16469)
DIMENSIONS=8
KINDS=('default','override','incomparable','agree','scope_conflict','withdraw',
       'late','wrong_role','absent')

@dataclass(frozen=True)
class Decision:
    value:int | None
    state:str
    refs:tuple[int,...]=()

def subsets(key):
    child=key
    while True:
        yield child
        if child==0:
            return
        child=(child-1)&key

def project(memory,role,relation,context,tick,known,method):
    candidates=[]
    memory.db.execute('BEGIN')
    try:
        for mask in subsets(context):
            atom=memory._read(role,str(mask),relation,tick,known)
            if atom is not None and (atom.conflict or atom.payload!='null'):
                candidates.append((mask,atom))
    finally:
        memory.db.rollback()
    if not candidates:
        return Decision(None,'absent')
    if method=='recent':
        selected=[e for e in candidates if e[1].tick==max(a.tick for _,a in candidates)]
    elif method=='count':
        n=max(mask.bit_count() for mask,_ in candidates)
        selected=[e for e in candidates if e[0].bit_count()==n]
    else:
        selected=[(m,a) for m,a in candidates
                  if not any(m!=w and m&w==m for w,_ in candidates)]
    values={a.payload for _,a in selected}
    if len(values)!=1 or any(a.conflict for _,a in selected):
        return Decision(None,'conflict')
    return Decision(int(next(iter(values))),'resolved',tuple(sorted(a.ref for _,a in selected)))

def scan(rows,role,rel,ctx,effective,known):
    groups={}
    active_bits={j for j in range(DIMENSIONS) if ctx>>j&1}
    for i,(who,m,tag,tick,value) in enumerate(rows,1):
        if (i<=known and tick<=effective and who==role and tag==rel and
                {j for j in range(DIMENSIONS) if m>>j&1}<=active_bits):
            groups.setdefault(m,[]).append((i,tick,value))
    active={}
    for m,updates in groups.items():
        latest=max(x[1] for x in updates)
        these=[(i,v) for i,t,v in updates if t==latest]
        if len({v for _,v in these})>1 or these[0][1] is not None:
            active[m]=these
    maximal={m:obj for m,obj in active.items()
             if not any(set(i for i in range(DIMENSIONS) if m>>i&1)
                        <set(i for i in range(DIMENSIONS) if other>>i&1)
                        for other in active)}
    if not maximal:
        return Decision(None,'absent')
    values={v for group in maximal.values() for _,v in group}
    if len(values)!=1:
        return Decision(None,'conflict')
    value=next(iter(values))
    assert value is not None
    return Decision(value,'resolved',tuple(sorted(obj[0][0] for obj in maximal.values())))

def fixture(seed):
    rng=random.Random(seed)
    for i in range(135):
        kind=KINDS[i%len(KINDS)]
        x,y,z,w=rng.sample([1<<j for j in range(DIMENSIONS)],4)
        ctx=x|y|z|w
        role='staff'
        rel=f'limit-{i}'
        rows=[(role,0,rel,9,10),('visitor',ctx,rel,12,99)]
        if kind=='override':
            rows.append((role,x|y,rel,4,20))
        if kind in ('incomparable','agree'):
            rows += [(role,x,rel,7,40),(role,y|z,rel,6,60 if kind=='incomparable' else 40)]
        if kind=='scope_conflict':
            rows += [(role,z,rel,2,40),(role,z,rel,2,50)]
        if kind in ('withdraw','late'):
            rows += [(role,y,rel,2,33),(role,y,rel,6,None if kind=='withdraw' else 55)]
        if kind=='wrong_role':
            rows.append(('visitor',x,rel,4,20))
        if kind=='absent':
            rows=rows[1:]
        rows.append((role,1<<next(j for j in range(DIMENSIONS) if not (ctx>>j&1)),rel,1,88))
        rng.shuffle(rows)
        probes=[(a,b) for a in (3,6,13) for b in (len(rows)//2,len(rows))]
        yield kind,rows,role,rel,ctx,probes

def run():
    stats={}
    with TemporaryDirectory() as root:
        for seed in SEEDS:
            dbpath=Path(root)/str(seed)
            db=ProofMemory(dbpath)
            offset=0
            try:
                for kind,rows,role,rel,ctx,probes in fixture(seed):
                    db.append((who,str(m),tag,tick,v) for who,m,tag,tick,v in rows)
                    db.close()
                    db=ProofMemory(dbpath)
                    for t,k in probes:
                        oracle=scan(rows,role,rel,ctx,t,k)
                        for method in ('recent','count','partial'):
                            raw=project(db,role,rel,ctx,t,k+offset,method)
                            actual=Decision(raw.value,raw.state,tuple(r-offset for r in raw.refs))
                            scores=stats.setdefault(method,{}).setdefault(kind,Counter())
                            scores.update(n=1,strict=actual==oracle,
                                exact=(actual.value,actual.state)==(oracle.value,oracle.state),
                                unsupported=oracle.value is None and actual.value is not None)
                            if method=='partial':
                                assert actual==oracle
                    offset+=len(rows)
            finally:
                db.close()
    return stats

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

"""Credit identity, replacement and coverage tests for exact net amounts."""
from collections import Counter
from dataclasses import dataclass
import json
import random

from proof_memory import ProofMemory

SEEDS=(15617,15633,15659,15679)

@dataclass(frozen=True)
class Post:
    item:str
    txn:str
    effective:int
    value:int | None
    owner:str='self'

def ledger(posts,manifest,until,known,method):
    if manifest is None and method!='open_world':
        return None
    if manifest is None:
        manifest={p.txn for p in posts[:known] if p.effective<=until and p.owner=='self' and p.txn}
    db=ProofMemory(':memory:')
    try:
        def slot(p):
            if not p.txn:
                return p.item
            return p.item if method=='collapse' else p.txn
        costs={p.item for p in posts if not p.txn}
        credits={slot(p) for p in posts[:known] if p.owner=='self' and p.txn in manifest}
        if method!='collapse':
            credits=manifest
        db.append([('self','cost','',0,sorted(costs)),('self','credit','',0,sorted(credits))])
        db.append([('self','credit' if p.txn else 'cost',slot(p),p.effective,p.value)
                   for p in posts[:known] if p.owner=='self' and (not p.txn or p.txn in manifest)])
        a=db.total('self','cost',effective=until)
        b=db.total('self','credit',effective=until)
        if a.value is None or b.value is None or b.value>a.value:
            return None
        return a.value-b.value
    finally:
        db.close()

def gold(posts,keys,until,known):
    if keys is None:
        return None
    contributions={}
    required={('',x.item) for x in posts if not x.txn}
    required|={(p.txn,p.item) for p in posts if p.txn in keys}
    assert len({t for t,_ in required if t})==len(keys)
    for t,item in required:
        active=[p for p in posts[:known] if (p.txn,p.item)==(t,item)
                and p.effective<=until and p.owner=='self']
        if not active:
            return None
        last=max(p.effective for p in active)
        values={p.value for p in active if p.effective==last}
        if len(values)!=1 or None in values:
            return None
        contributions[t,item]=next(iter(values))*(-1 if t else 1)
    total=sum(contributions.values())
    return total if total>=0 else None

def batch(seed):
    rng=random.Random(seed)
    kinds=('none','installments','duplicate','revision','conflict','other_owner',
           'late_known','open','same_day','tombstone','future')
    for i in range(198):
        case=kinds[i%len(kinds)]
        value=rng.randrange(100,500)*100
        a,b=rng.randrange(10,20)*100,rng.randrange(20,40)*100
        r1,r2=f'credit-{i}-1',f'credit-{i}-2'
        rows=[Post('lamp','',1,value)]
        members=set()
        if case!='none':
            rows.append(Post('lamp',r1,2,a))
            members={r1}
        if case in ('installments','same_day','late_known','future'):
            rows.append(Post('lamp',r2,2 if case=='same_day' else 9 if case=='future' else 3,b))
            members.add(r2)
        if case=='other_owner':
            rows[-1]=Post('lamp',r1,2,a,'other')
        if case=='duplicate':
            rows.append(Post('lamp',r1,2,a))
        if case in ('revision','conflict','tombstone'):
            rows.append(Post('lamp',r1,2 if case=='conflict' else 4,
                             None if case=='tombstone' else a+100))
        if case=='open':
            members=None
        rng.shuffle(rows)
        if case=='late_known':
            rows.sort(key=lambda r:r.txn==r2)
        yield case,rows,members,5,len(rows)-(case=='late_known')

def run():
    out={}
    for seed in SEEDS:
        for case,posts,scope,cut,known in batch(seed):
            expected=gold(posts,scope,cut,known)
            for method in ('collapse','open_world','identity'):
                actual=ledger(posts,scope,cut,known,method)
                stat=out.setdefault(method,{}).setdefault(case,Counter())
                stat.update(n=1,exact=actual==expected,
                            supported=expected is not None and actual==expected,
                            wrong=expected is not None and actual not in (expected,None),
                            unsupported=expected is None and actual is not None)
    return out

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

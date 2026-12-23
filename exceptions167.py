"""Compare scope frontier with a batched reducer without a SQL anti-join."""
from collections import Counter
import json
from pathlib import Path
import random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from exceptions164 import Decision
from exceptions165 import sparse
from exceptions166 import QUERY
from proof_memory import ProofMemory

SEEDS=(16711,16741,16763)
VERSIONS=(3,24)
PREFIX=QUERY.split('SELECT a.ref,a.value,a.conflict')[0]
BATCH=PREFIX+'SELECT mask,ref,value,conflict FROM active'

def merged(memory,actor,rel,ctx,tick,known):
    rows=memory.db.execute(BATCH,dict(role=actor,relation=rel,context=ctx,
                                    effective=tick,known=known)).fetchall()
    top=[]
    for m,r,v,c in sorted(rows,key=lambda row:(-row[0].bit_count(),row[0])):
        if not any(m&w==m for w,*_ in top):
            top.append((m,r,v,c))
    vals={v for _,_,v,_ in top}
    if not vals:
        return Decision(None,'absent')
    if len(vals)>1 or any(c for *_,c in top):
        return Decision(None,'conflict')
    return Decision(int(next(iter(vals))),'resolved',tuple(sorted(r for _,r,_,_ in top)))

def fixture(rng,versions,prefix):
    roles=('writer','reviewer')
    names=('allowance','threshold')
    for trial in range(32):
        kind=('coherent','mixed','override','withdrawal')[trial%4]
        where=roles[trial%len(roles)]
        relation=f'{prefix}-{names[trial//2%2]}-{trial}'
        flags=rng.sample(range(16),12)
        context=sum(1<<x for x in flags)
        scopes={0}
        while len(scopes)<128:
            scopes.add(sum(1<<j for j in rng.sample(range(16),rng.randint(1,7))))
        rows=[]
        for sub in sorted(scopes):
            value=7 if kind=='coherent' else rng.randint(1,6)
            rows.extend((where,str(sub),relation,t,value) for t in range(1,versions+1))
        if kind in ('override','withdrawal'):
            rows.append((where,str(context),relation,2,93))
        rng.shuffle(rows)
        if kind=='withdrawal':
            rows.append((where,str(context),relation,versions+1,None))
        # An irrelevant role is intentionally mixed into the journal.
        rows.append((roles[1-roles.index(where)],str(context),relation,2,101))
        yield kind,where,relation,context,rows

def bench(seed,path):
    rng=random.Random(seed)
    memory=ProofMemory(path)
    memory.db.execute('CREATE INDEX by_predicate ON event(actor,item,scope,tick,id)')
    stats={}
    try:
        for versions in VERSIONS:
            times={key:[] for key in ('batch','frontier')}
            counts=Counter()
            for i,(kind,who,rel,ctx,rows) in enumerate(fixture(rng,versions,str(versions))):
                memory.append(rows)
                mark=memory.db.execute('SELECT max(id) FROM event').fetchone()[0]
                for tick,known in ((versions//2+1,mark-2),(versions+1,mark)):
                    args=(who,rel,ctx,tick,known)
                    funcs={'batch':lambda:merged(memory,*args),
                           'frontier':lambda:sparse(memory,*args,True)[0]}
                    out={}
                    for name in (('batch','frontier') if i%2 else ('frontier','batch')):
                        start=perf_counter_ns()
                        out[name]=funcs[name]()
                        times[name].append(perf_counter_ns()-start)
                    assert out['batch']==out['frontier']
                    counts[(kind,out['batch'].state)]+=1
                    if kind=='coherent' or kind=='override':
                        assert out['batch'].value in (7,93)
            stats[versions]=dict(counts={f'{k}:{v}':n for (k,v),n in counts.items()},
                                 median_us={m:round(median(t)/1000,3) for m,t in times.items()})
        return stats
    finally:
        memory.close()

def run():
    with TemporaryDirectory() as directory:
        return {seed:bench(seed,Path(directory)/str(seed)) for seed in SEEDS}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

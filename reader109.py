"""Paired reader timings for sparse, shared and revised histories."""
import json,random,statistics,tempfile
from pathlib import Path
from time import perf_counter
from clarify82 import Clarified
from target108 import TargetFirst

SEEDS=(10913,10939,10963)
SIZE=2400
PROBES=160

def fixture(db,layout,seed,n=SIZE):
    rng=random.Random(seed)
    db.write('Ada',0,'I hate tea.')
    for j in range(n):
        t=rng.randrange(40)
        if layout=='sparse':
            db.write('Ada',t,f'Maybe I like item{j}.')
        elif layout=='shared':
            db.write(f'actor{j%140}',t,'Maybe I like tea.')
        elif layout=='all_pending':
            db.write('Ada',t,'Maybe I like tea.')
        else:
            rid=db.write('Ada',t,'Maybe I like tea.')
            if j%3==0:
                db.clarify('Ada',t+2,rid,13,'tea',1,'confirm' if j%2 else 'reject')
            if j%11==0:
                db.write('Ada',t+3,'undo',rid)
    own=db.write('Ada',15,'Maybe I like tea.')
    if layout!='all_pending':
        db.clarify('Ada',23,own,13,'tea',1,'confirm')
    head=db.db.execute('select max(id) from journal').fetchone()[0]
    return [(rng.choice(('Ada','Ada','actor9')),rng.choice(('tea','tea','unknown')),
             rng.randrange(45),rng.randrange(1,head+1)) for _ in range(PROBES)]


def compare(path,layout,seed,reader=TargetFirst,n=SIZE):
    db=Clarified(path)
    probes=fixture(db,layout,seed,n)
    db.db.close()
    times={0:[],1:[]}
    results=[]
    for i in (0,1,1,0) if seed%2 else (1,0,0,1):
        db=(Clarified,reader)[i](path)
        start=perf_counter()
        states=[db.view(*q) for q in probes]
        times[i].append(perf_counter()-start)
        db.db.close()
        results.append(states)
    assert all(states==results[0] for states in results)
    from hashlib import sha256
    return dict(probes=len(probes),digest=sha256(repr(results[0]).encode()).hexdigest(),
                bytes=path.stat().st_size,seconds=[round(statistics.mean(v),6) for v in times.values()])

def run():
    with tempfile.TemporaryDirectory() as folder:
        return {layout:[compare(Path(folder)/f'{layout}-{seed}.db',layout,seed)
                        for seed in SEEDS] for layout in ('sparse','shared','revised')}
if __name__=='__main__':
    print(json.dumps(run(),indent=2))

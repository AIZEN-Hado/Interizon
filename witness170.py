"""Find canonical two-source witness receipts with exact historical visibility."""
from collections import Counter
import json
from pathlib import Path
import random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from exceptions169 import check, conflict_receipt
from proof_memory import ProofMemory

SEEDS=(17017,17039,17053)
FRONTIER="""
SELECT DISTINCT scope FROM event
WHERE actor=? AND item=? AND tick<=? AND id<=?
  AND (CAST(scope AS INT)&?)=CAST(scope AS INT)
"""
OPPOSITE="""
SELECT id,payload FROM event
WHERE actor=? AND scope=? AND item=? AND tick=? AND id<=? AND payload<>?
ORDER BY id LIMIT 1
"""
BATCH="""
WITH visible AS (
    SELECT scope,id,tick,payload FROM event
    WHERE actor=? AND item=? AND tick<=? AND id<=?
      AND (CAST(scope AS INT)&?)=CAST(scope AS INT)
), latest AS (SELECT scope,max(tick) AS t FROM visible GROUP BY scope)
SELECT v.scope,min(v.id),v.payload
FROM visible v JOIN latest l ON v.scope=l.scope AND v.tick=l.t
GROUP BY v.scope,v.payload
"""

def frontier(memory,role,topic,context,tick,known):
    present=[]
    refs=[]
    masks=[int(m) for m, in memory.db.execute(FRONTIER,(role,topic,tick,known,context))]
    for mask in sorted(masks,key=lambda m:(-m.bit_count(),m)):
        if any(mask&top==mask for top in present):
            continue
        atom=memory._read(role,str(mask),topic,tick,known)
        if atom is None or (atom.payload=='null' and not atom.conflict):
            continue
        present.append(mask)
        refs.append((atom.ref,atom.payload))
        if atom.conflict:
            other=memory.db.execute(OPPOSITE,(role,str(mask),topic,atom.tick,
                                               known,atom.payload)).fetchone()
            assert other is not None
            refs.append(other)
    return refs

def batched(memory,role,topic,context,tick,known):
    grouped={}
    for mask,ref,payload in memory.db.execute(BATCH,(role,topic,tick,known,context)):
        grouped.setdefault(int(mask),[]).append((ref,payload))
    active=[m for m,rr in grouped.items() if len(rr)>1 or rr[0][1]!='null']
    return [pair for m in active if not any(m!=upper and m&upper==m for upper in active)
            for pair in grouped[m]]

def receipt(memory,role,topic,ctx,tick,known,mode):
    memory.db.execute('BEGIN')
    try:
        if known is None:
            known=memory.db.execute('SELECT coalesce(max(id),0) FROM event').fetchone()[0]
        entries=sorted(mode(memory,role,topic,ctx,tick,known))
        if entries:
            first=entries[0]
            for second in entries[1:]:
                if first[1]!=second[1]:
                    return (role,topic,ctx,tick,known,(first[0],second[0]))
        return None
    finally:
        memory.db.rollback()

def trial(seed,path):
    rng=random.Random(seed)
    db=ProofMemory(path)
    db.db.execute('CREATE INDEX by_topic ON event(actor,item,scope,tick,id)')
    records=[]
    archived=[]
    times={arm:[] for arm in ('scan','batch','frontier')}
    metrics=Counter()
    try:
        for i in range(36):
            name=f'criterion-{i}'
            terms=rng.sample([1<<b for b in range(14)],9)
            ctx=sum(terms)
            mode=i%4
            masks={sum(rng.sample(terms,rng.randrange(1,5))) for _ in range(80)}
            generated=[('owner',m,name,t,4 if mode==0 else rng.randint(1,8))
                       for m in sorted(masks) for t in range(1,25)]
            if mode in (1,2):
                generated += [('owner',ctx,name,22,None),('owner',ctx,name,22,9)]
                generated += [('owner',ctx,name,22,9),('owner',ctx,name,22,9)]
                if mode==2:
                    generated.append(('owner',ctx,name,25,7))
            rng.shuffle(generated)
            records.extend(generated)
            db.append((a,str(m),tag,t,v) for a,m,tag,t,v in generated)
            for tick,known in ((16,len(records)-16),(24,None),(30,None)):
                args=('owner',name,ctx,tick,known)
                funcs={'scan':lambda:conflict_receipt(db.db,*args)[0],
                       'batch':lambda:receipt(db,*args,batched),
                       'frontier':lambda:receipt(db,*args,frontier)}
                actual={}
                order=list(funcs)
                rng.shuffle(order)
                for arm in order:
                    begin=perf_counter_ns()
                    actual[arm]=funcs[arm]()
                    times[arm].append(perf_counter_ns()-begin)
                assert actual['scan']==actual['frontier']==actual['batch']
                if actual['frontier']:
                    assert check(actual['frontier'],records)
                    archived.append(actual['frontier'])
                    metrics['conflicts']+=1
                metrics['queries']+=1
            rows=[('owner',ctx,name,31,9)]
            records.extend(rows)
            db.append((a,str(m),topic,t,v) for a,m,topic,t,v in rows)
    finally:
        db.close()
    db=ProofMemory(path)
    try:
        for item in archived:
            assert receipt(db,*item[:5],mode=frontier)==item
            metrics['replayed']+=1
    finally:
        db.close()
    return dict(criteria=metrics,median_us={k:round(median(ls)/1000,3) for k,ls in times.items()})

def run():
    with TemporaryDirectory() as location:
        return {seed:trial(seed,Path(location)/str(seed)) for seed in SEEDS}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

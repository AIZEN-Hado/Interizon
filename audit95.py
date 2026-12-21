"""Reference-oracle stress of the default on-disk memory implementation."""
import json
import random
import tempfile
from collections import Counter
from pathlib import Path
from branch import Ledger,pack_snapshot,unpack_snapshot

SEEDS=(9521,9543,9567,9593,9601,9613,9631,9677)

def oracle(rows,key,t,known):
    eligible=[(time,idx,sign) for idx,(k,time,sign) in enumerate(rows,1)
              if idx<=known and k==key and time<=t]
    if not eligible:
        return 0,[]
    current=max(r[0] for r in eligible)
    chosen=[(idx,sign) for time,idx,sign in eligible if time==current]
    return sum(set(sign for _,sign in chosen)),[idx for idx,_ in chosen]

def graph(rows,actor,h,t):
    frontier={actor}
    edges={(key[1],key[2]) for key,time,_ in rows if key[0]=='edge' and time<=t}
    for _ in range(h):
        frontier={q for p,q in edges if p in frontier}
    return frontier

def trial(seed,path):
    rng=random.Random(seed)
    rows=[]
    db=Ledger(path)
    people=('ada','ben','cora','dax','eli','fay')
    def write(text,a,key,t,sign=1):
        idx=db.write_memory(text,a,t)
        rows.append((key,t,sign))
        assert idx==len(rows)
    for i in range(64):
        write(f'ada likes x{i}','ada',('pref','ada',f'x{i}'),0)
    compact=len(pack_snapshot(db,'ada'))
    for n in range(512):
        t=rng.randrange(24)
        actor,other=rng.sample(people,2)
        if n%7==0:
            write(f'{actor} follows {other}',actor,('edge',actor,other),t)
        elif n%7==1:
            item=f'o{rng.randrange(8)}'
            write(f'{actor} gave {item} to {other}',actor,('give',actor,item,other),t)
        else:
            a='ada' if n%2 else actor
            item=f'x{rng.randrange(64)}'
            verb,sign=rng.choice([('likes',1),('hates',2)])
            write(f'{a} {verb} {item}',a,('pref',a,item),t,sign)
    probes=[]
    for i in range(400):
        k,t,_=rng.choice(rows)
        mode='role_swap' if k[0]=='give' and i%2 else k[0]
        if mode=='role_swap':
            k=(k[0],k[3],k[2],k[1])
        when=rng.randrange(25)
        known=rng.randrange(len(rows)+1)
        probes.append((mode,k,when,known))
    out=Counter()
    for phase in ('live','reopen'):
        for mode,key,t,known in probes:
            expected=oracle(rows,key,t,known)
            assert db.query_memory(key,t,known)==expected,(seed,phase,key,t,known)
            out[phase+'_'+mode]+=1
            if expected[0] in (0,3):
                out[phase+('_unknown' if expected[0]==0 else '_conflict')]+=1
        for a in people:
            for h in (2,3,4):
                for t in (4,11,23):
                    assert db.reach(a,h,t)==graph(rows,a,h,t)
                    out[phase+'_multihop']+=1
            expected=[oracle(rows,('pref',a,f'x{i}'),24,len(rows))[0] for i in range(64)]
            packed=pack_snapshot(db,a)
            assert list(unpack_snapshot(packed,6))==expected
            assert db.group(a)==tuple(expected.count(x) for x in range(4))
            out[phase+'_abstraction']+=1
            if phase=='reopen':out['mixed_packed_bytes']+=len(packed)
        db.db.close()
        if phase=='live':db=Ledger(path)
    out['homogeneous_packed_bytes']=compact
    return out

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        results={seed:trial(seed,Path(folder)/str(seed)) for seed in SEEDS}
        print(json.dumps(results,indent=2))

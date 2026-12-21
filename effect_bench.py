"""Synthetic lexical alias induction under confounding and missing feedback."""
import json,itertools,random
import numpy as np
from effects import Profiles,score,decode,canonical_after

# Six axes = two contexts x three sensors. Direction and role order vary separately.
MEANINGS=list(itertools.product(range(2),range(3),(-1,1),range(2)))
VIEWS={'words':('context',),'roles':('context','role'),
       'unsigned':('context','role','change'),'effects_only':('signed',),
       'signed':('context','role','signed')}

def draw(seed,count,scenario,orientation=None):
    rng=random.Random(seed)
    m=Profiles()
    ref=MEANINGS.copy()
    rng.shuffle(ref)
    # Some senses have multiple query expressions. No bijection is assumed.
    test=MEANINGS.copy()+rng.choices(MEANINGS,k=12)
    rng.shuffle(test)
    phrases=[f"symbol{v}" for v in rng.sample(range(10000),len(test)+len(ref))]
    for j,(topic,field,sign,flip) in enumerate(ref+test):
        anchor=j<len(ref)
        for step in range(48 if anchor else count):
            a,b=f"e{rng.randrange(200)}",f"f{rng.randrange(200)}"
            left,right=(a,b) if flip else (b,a)
            if rng.random()<.15: left,right=right,left
            types={a:rng.randrange(2),b:rng.randrange(2,4)}
            ctx=topic if rng.random()>.18 else 1-topic
            # Anonymous sensor channels are shared across streams.
            base={i:rng.randrange(1000) for i in range(3)}
            after=base.copy()
            channel=field if rng.random()>.16 else rng.randrange(3)
            direction=sign if rng.random()>.15 else -sign
            if not anchor and scenario=='inverted': direction=-direction
            after[channel]+=direction
            if rng.random() < (.30 if anchor else {'standard':.30,'sparse':.85,'blind':1,'inverted':.30}[scenario]):
                after=None
            if not anchor and orientation is not None:
                after=canonical_after(base,after,orientation)
            m.observe(f"{left} {phrases[j]} {right}",ctx,types,base,after)
    return m.matrix(phrases),ref,test

def evaluate(seed,count,scenario):
    x,ref,test=draw(seed,count,scenario)
    n=len(ref)
    out={}
    for key,views in VIEWS.items():
        s=score(x,n,views)
        # Always choose one for raw accuracy. Separately evaluate abstention.
        preds=s.argmax(axis=1)
        if key=='signed':
            margin=decode(s,.18)
            out['accepted']=int(sum(margin>=0))
            out['accepted_wrong']=sum(j>=0 and ref[j]!=t for j,t in zip(margin,test))
        out[key]=sum(ref[j]==t for j,t in zip(preds,test))
        if key in ('signed','unsigned'):
            out[key+'_opposite']=sum(ref[j]==(a,b,-c,d) for j,(a,b,c,d) in zip(preds,test))
            out[key+'_swap']=sum(ref[j]==(a,b,c,1-d) for j,(a,b,c,d) in zip(preds,test))
    return {k:int(v) for k,v in out.items()}

def benchmark():
    for scenario in ('standard','sparse','blind','inverted'):
        for count in (4,12,32):
            rows=[evaluate(seed,count,scenario) for seed in range(101,131)]
            yield dict(scenario=scenario,episodes=count,queries=len(rows)*36,
                       **{k:sum(r[k] for r in rows) for k in rows[0]})

if __name__=='__main__':
    for row in benchmark(): print(json.dumps(row),flush=True)

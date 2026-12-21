"""Follow-up controls. Probe outcomes are simulated and external to phrase learning."""
import json, random
import numpy as np
from effect_bench import draw,VIEWS
from effects import calibrate,score,decode,bracket

def probes(seed,inverted,error):
    rng=random.Random(seed+403)
    pairs={}
    for field in range(3):
        pairs[field]=[]
        for j in range(9):
            move=(-1)**j
            obs=move*(-1 if inverted else 1)*(-1 if rng.random()<error else 1)
            pairs[field].append((move,obs))
    return calibrate(pairs)

def run(seed,mode,paired=False):
    scenario='standard' if mode=='standard' else 'inverted'
    orientation=probes(seed,mode not in ('standard','stale','transient'),.25 if mode=='noisy' else .05)
    if paired:
        end=probes(seed+15000,mode not in ('standard','transient'),.25 if mode=='noisy' else .05)
        orientation=bracket(orientation,end)
    x,ref,test=draw(seed,12,scenario,orientation)
    n=len(ref)
    gold=np.array([ref.index(t) for t in test])
    # A simple per-view empirical mode vote. Each view casts one vote.
    votes=np.zeros((len(test),n))
    for key in VIEWS['signed']:
        y=x[key]
        if y.shape[1]:
            k=y.argmax(axis=1)
            votes+=(k[n:,None]==k[None,:n]) & (y[n:].sum(axis=1)>0)[:,None]
    s=score(x,n,VIEWS['signed'])
    pred=decode(s,.18)
    # Reject decisions with fewer than four observed signed changes.
    pred[x['signed'][n:].sum(axis=1)<4]=-1
    accepted=pred>=0
    return dict(total=len(test),mode_vote=int((votes.argmax(axis=1)==gold).sum()),
                signed=int((s.argmax(axis=1)==gold).sum()),accepted=int(accepted.sum()),
                errors=int(((pred!=gold)&accepted).sum()),masked=list(orientation.values()).count(0))

if __name__=='__main__':
    for mode in ['standard','inverted','noisy','stale']:
        results=[run(seed,mode) for seed in range(401,431)]
        print(json.dumps(dict(condition=mode,**{k:sum(r[k] for r in results) for k in results[0]})))

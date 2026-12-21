"""Compare complete sequential archives, one stream at a time."""
import json,sys
import numpy as np
from adaptive import Archive,restore

POLICIES=("plain","ordered","frozen","always","adaptive","reorder","delta","hybrid")
CASES=("stable","abrupt","gradual","split_merge","noise","random","persistent")

def stream(case,seed,r=128,c=512,steps=12):
    rng=np.random.default_rng(seed)
    g=rng.integers(0,16,c)
    new=rng.integers(0,16,c)
    order=rng.permutation(c)
    previous=None
    for t in range(steps):
        labels=g.copy()
        if case=="abrupt" and 4<=t<9: labels=new
        if case=="gradual":
            change=order[:int(c*t/(steps-1))]
            labels[change]=new[change]
        if case=="split_merge":
            if 4<=t<8: labels=g*2+new%2
            if t>=8: labels=g//2
        noise=.5 if case=="random" else (.23 if case=="noise" and 4<=t<8 else .075)
        x=rng.integers(0,2,(r,32),dtype=np.uint8)[:,labels]
        x^=(rng.random(x.shape)<noise).astype(np.uint8)
        x+=1
        mask=rng.random(x.shape)<.025
        x[mask]=rng.choice([0,3],mask.sum())
        if case=="persistent" and previous is not None:
            x=np.where(rng.random(x.shape)<.95,previous,x)
        previous=x
        yield x

def benchmark(case,seed):
    frames=list(stream(case,seed))
    for policy in POLICIES:
        ar=Archive(frames[0].shape,policy)
        for x in frames: ar.append(x)
        # Decode only after the last layout has been chosen, from bytes alone.
        for x,y in zip(frames,restore(bytes(ar.data)),strict=True):
            np.testing.assert_array_equal(x,y)
        yield dict(case=case,seed=seed,policy=policy,size=len(ar.data),stats=ar.stats)

if __name__=="__main__":
    for seed in range(101,106):
        for case in CASES:
            for row in benchmark(case,seed):
                print(json.dumps(row),flush=True)

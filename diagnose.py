from blocked import Blocked
from multistep import dynamics,A
import random
from collections import Counter

def train(f,seed):
    rng=random.Random(seed+10000)
    s,p=0,6
    trace=[]
    for _ in range(160):
        a=rng.choice(A)
        y=f(s,p,a)
        trace.append((s,p,a,y))
        s,p=y,a
    return trace

if __name__=='__main__':
    for kind in ['majority','triple']:
        counts=Counter()
        for seed in range(3201,3221):
            f=dynamics(seed,kind)
            t=train(f,seed)
            model=Blocked()
            model.learn(t)
            seen={(s,p) for s,p,a,y in t}
            for s in range(64):
                for p in A:
                    counts['seen' if (s,p) in seen else 'unseen','error' if model(s,p,0)!=f(s,p,0) else 'right']+=1
        print(kind,counts)

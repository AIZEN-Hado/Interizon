from collect_walk import A,Blocked,evaluate,compare
from random_rules import environment
from collections import Counter,defaultdict
import random,json,sys

def collect(f,seed,policy,kind,rate=.20):
    rng=random.Random(seed+10000)
    noise=random.Random(seed+100000)
    other=random.Random(seed+200000)
    previous_flip=0
    s,p=0,6
    actions,pairs=Counter(),Counter()
    effects=defaultdict(Counter)
    trace=[]
    for _ in range(160):
        flip=(1<<noise.randrange(6)) if noise.random()<rate else 0
        x=s^(flip if kind=='input' else 0)
        if kind=='independent': x=s^(1<<other.randrange(6) if other.random()<rate else 0)
        if kind=='shared': x=s^previous_flip
        previous_flip=flip
        ctr=effects[p]
        est=x^(ctr.most_common(1)[0][0] if ctr else 0)
        confidence=(max(ctr.values(),default=0)+1)/(sum(ctr.values())+2)
        weight={'guided':4,'balanced':0,'discount':4*max(0,2*confidence-1)}[policy]
        costs=[actions[j]+weight*pairs[est,j] for j in A]
        a=rng.choice([j for j in A if costs[j]==min(costs)])
        y=f(s,p,a)
        z=y^(flip if kind in ('output','independent','shared') else 0)
        effects[p][x^z]+=1
        pairs[x,p]+=1
        actions[a]+=1
        trace.append((x,p,a,z))
        s,p=y,a
    return trace

def sweep(first,n,methods,kinds):
    for seed in range(first,first+n):
        f=environment(seed)
        for kind in kinds:
            for name,policy,transform in methods:
                t=transform(collect(f,seed,policy,kind))
                row=evaluate(f,t,seed,Blocked())
                print(json.dumps(dict(row,kind=kind,method=name)),flush=True)
def raw(t):return t

if __name__=='__main__':
    sweep(5101,20,[(p,p,raw) for p in ('balanced','guided')],['clean','input','output'])

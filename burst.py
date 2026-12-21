"""Shared observation faults. Ground truth is used only for scoring."""
import random,json
from collections import Counter,defaultdict
from random_rules import environment
from collect_walk import A,Blocked,evaluate
from path_repair import repair

def stream(seed,kind):
    f=environment(seed)
    rng=random.Random(seed+10000)
    noise=random.Random(seed+100000)
    mask=0
    actual=[0]
    trace=[]
    actions,pairs=Counter(),Counter()
    effects=defaultdict(Counter)
    x,p=0,6
    for t in range(160):
        est=x^(effects[p].most_common(1)[0][0] if effects[p] else 0)
        keys=[actions[j]+4*pairs[est,j] for j in A]
        a=rng.choice([j for j in A if keys[j]==min(keys)])
        actual.append(f(actual[-1],p,a))
        if t%(4 if kind=='burst' else 1)==0:
            mask=0
            if kind!='clean' and noise.random()<.2:
                for b in noise.sample(range(6),2 if kind=='double' else 1):
                    mask|=1<<b
        y=actual[-1]^mask
        trace.append((x,p,a,y))
        effects[p][x^y]+=1
        pairs[x,p]+=1
        actions[a]+=1
        x,p=y,a
    return trace,actual

def assess(raw,candidate,actual):
    counts=dict(corrupt=0,fixed=0,harm=0,wrong=0,unchanged=0)
    for (_,_,_,x),(_,_,_,z),gt in zip(raw,candidate,actual[1:],strict=True):
        counts['corrupt']+=int(x!=gt)
        k='unchanged' if x==z else 'fixed' if z==gt else 'harm' if x==gt else 'wrong'
        counts[k]+=1
    return counts

def run(start,n,methods,goals=False):
    for seed in range(start,start+n):
        for kind in ('clean','single','double','burst'):
            t,truth=stream(seed,kind)
            for name,fn in methods.items():
                u=fn(t)
                counts=assess(t,u,truth)
                assert sum(counts[k] for k in ('fixed','harm','wrong','unchanged'))==160
                if goals: counts['solved']=evaluate(environment(seed),u,seed,Blocked())['solved']
                print(json.dumps(dict(seed=seed,kind=kind,method=name,**counts)),flush=True)
def summary(path):
    data=defaultdict(Counter)
    with open(path) as f:
        for row in map(json.loads,f):
            data[row.pop('kind'),row.pop('method')].update(row)
    print('condition method corrupt fixed harm wrong solved')
    for key,d in data.items():print(*key,*(d[k] for k in ['corrupt','fixed','harm','wrong','solved']))

if __name__=='__main__':
    run(6101,40,{'legacy':lambda t:repair(t,True)})

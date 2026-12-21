from multistep import dynamics,A,plan,execute
from blocked import Blocked
from collections import Counter,defaultdict
from rollout import compare
import random,json,sys

def walk(f,seed,policy,length=160):
    rng=random.Random(seed+10000)
    s,p=0,6
    trace=[]
    actions=Counter()
    pairs=Counter()
    effects=defaultdict(Counter)
    for _ in range(length):
        if policy=='random': a=rng.choice(A)
        else:
            # Predict state at the time this action will take effect.
            est=s^(effects[p].most_common(1)[0][0] if effects[p] else 0)
            if policy=='current': est=s
            def cost(j):
                return actions[j]+(4*pairs[est,j] if policy in ('guided','current') else 0)
            keys=[cost(j) for j in A]
            a=rng.choice([j for j in A if keys[j]==min(keys)])
        y=f(s,p,a)
        effects[p][s^y]+=1
        pairs[s,p]+=1
        actions[a]+=1
        trace.append((s,p,a,y))
        s,p=y,a
    return trace

def evaluate(f,t,seed,model):
    model.learn(t)
    rng=random.Random(seed+50000)
    solved=0
    for s in rng.sample(range(64),8):
        goals=[g for g,path in plan(f,s).items() if len(path)>=3]
        routes=plan(model,s)
        solved+=sum(g in routes and execute(f,s,routes[g])==g for g in rng.sample(goals,8))
    return dict(seed=seed,solved=solved,coverage=len({(s,p) for s,p,a,y in t}),
                exact=sum(model(s,p,0)==f(s,p,0) for s in range(64) for p in A))

def report(rows,pairs):
    compare(rows,pairs)
    for k in sorted(set((r['kind'],r['method']) for r in rows)):
        subset=[r for r in rows if (r['kind'],r['method'])==k]
        print(k,'coverage, exact',*(sum(r[m] for r in subset)/len(subset) for m in ('coverage','exact')))

if __name__=='__main__':
    rows=[]
    for kind in ['majority','triple']:
        for seed in range(3301,3321):
            f=dynamics(seed,kind)
            for method in ['random','balanced','guided']:
                row=dict(kind=kind,method=method,**evaluate(f,walk(f,seed,method),seed,Blocked()))
                print(json.dumps(row),flush=True)
                rows.append(row)
    if len(rows)!=120: raise ValueError

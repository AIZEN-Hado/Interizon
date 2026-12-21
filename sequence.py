import random,json,sys
from conditional import Conditional
from multistep import plan,execute,dynamics,A
from collections import defaultdict
def score(seed,kind,length,models):
    f=dynamics(seed,kind)
    rng=random.Random(seed+10000)
    t=[]
    s,p=0,6
    for i in range(length):
        a=rng.choice(A)
        y=f(s,p,a)
        t.append((s,p,a,y))
        s,p=y,a
    rng=random.Random(seed+50000)
    tasks={}
    for s in rng.sample(range(64),8):
        goals=[g for g,path in plan(f,s).items() if len(path)>=3]
        tasks[s]=rng.sample(goals,8)
    for name,m in models:
        m.learn(t)
        solved=0
        for s,goals in tasks.items():
            paths=plan(m,s)
            solved+=sum(g in paths and execute(f,s,paths[g])==g for g in goals)
        exact=sum(m(s,p,0)==f(s,p,0) for s in range(64) for p in A)
        yield dict(seed=seed,kind=kind,length=length,method=name,solved=solved,exact=exact)
def run(file,first,kind,length,methods):
    totals=defaultdict(lambda:[0,0])
    with open(file,'x') as out:
        for seed in range(first,first+20):
            for r in score(seed,kind,length,methods()):
                assert 0<=r['solved']<=64 and 0<=r['exact']<=448
                print(json.dumps(r),file=out)
                z=totals[r['method']]
                z[0]+=r['solved']
                z[1]+=r['exact']
    print('out of 1280 goals and 8960 transitions',dict(totals))
def controls():
    return [('mask2',Conditional('rule')),('mask3',Conditional('rule',3)),('tree3',Conditional('tree',3))]
if __name__=='__main__':run('first.jsonl',2101,'triple',160,controls)

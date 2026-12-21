import numpy as np,json
from jitter import execute,world,schedule
from align import align

def experiment(seed,key):
    rng=np.random.default_rng(90000+seed)
    order,delay=world(seed)
    n=160
    delays=np.tile(delay,(n,1))
    for start in (rng.integers(24,57),rng.integers(64,101),rng.integers(110,149)):
        step=1 if key=='sync' else rng.integers(0,3,6)
        delays[start:]=1+(delays[start:]-1+step)%3
    a=rng.integers(7,size=n)
    obs=execute(a,order,schedule(a,delays,.2,rng))[:n+1]
    obs[1:]^=(rng.random(n)<.2)*(1<<rng.integers(6,size=n))
    estimates=dict((m,c) for m,c,_ in align(a,obs))
    inv=np.argsort(order)
    methods={'fixed':estimates['aligned']%6,'aligned':estimates['aligned'],
             'per_bit':estimates['per_bit'],'known_base':inv+6*(delays[-1,inv]-1)}
    noise=(rng.random((64,6))<.2)*rng.integers(1,3,(64,6))
    for name,code in methods.items():
        hit=lasting=settled=0
        for goal in range(1,64):
            bits=sorted([b for b in range(6) if goal>>b&1],key=lambda b:-(code[b]//6))
            act=code[bits]%6
            lags=1+(delays[-1,act]-1+noise[goal,act])%3
            path=execute(act,order,lags)
            # Tick indices 0..5. Pad settled paths to the deadline.
            tail=path[min(6,len(path)-1):]
            hit+=int(tail[0]==goal)
            lasting+=int(np.all(tail==goal))
            settled+=int(path[-1]==goal)
        yield dict(seed=seed,case=key,mode=name,hit=hit,lasting=lasting,settled=settled)

def report(file):
    rows=[json.loads(line) for line in open(file)]
    for case in ('sync','individual'):
        def scores(m):
            return np.array([[r[k] for k in ('hit','lasting','settled')] for r in rows if r['case']==case and r['mode']==m])
        for m in ['fixed','aligned','per_bit','known_base']:
            s=scores(m)
            diff=(s[:,0]-scores('fixed')[:,0])*100/63
            ci=np.quantile(np.random.default_rng(21).choice(diff,(10000,len(s))).mean(1),[.025,.975])
            print(case,m,s.sum(0),np.round([diff.mean(),*ci],2))
if __name__=='__main__':
    for seed in range(8801,8861):
        for kind in ['sync','individual']:
            for row in experiment(seed,kind):print(json.dumps(row))

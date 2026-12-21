"""Issue-time delay changes. One scheduled state toggle per non-idle instruction."""
import json
import numpy as np
from lag import features,changes,world,linear_sum_assignment

def schedule(actions,delay,jitter,rng):
    base=delay[np.arange(len(actions)),np.minimum(actions,5)]
    return 1+(base-1+(rng.random(len(actions))<jitter)*rng.integers(1,3,len(actions)))%3

def execute(actions,order,lags):
    # Include three final idle ticks. Collisions compose at the arrival tick.
    delta=np.zeros(len(actions)+3,dtype=int)
    use=actions!=6
    np.bitwise_xor.at(delta,(np.arange(len(actions))+lags)[use],1<<order[actions[use]])
    return np.r_[0,np.bitwise_xor.accumulate(delta)]

def assignment(cost):
    d=cost.reshape(3,6,6)
    i,j=linear_sum_assignment(d.min(0))
    code=np.zeros(6,int)
    code[j]=i+6*d.argmin(0)[i,j]
    return cost[code,np.arange(6)].sum(),code

def estimate(actions,obs):
    X=features(actions)
    mismatch=(X[:,:,None]!=changes(obs)[:,None,:])
    cs=np.concatenate([np.zeros((1,18,6)),mismatch.cumsum(axis=0)])
    loss,code=assignment(cs[-1])
    yield 'full',code,0
    yield 'recent',assignment(cs[-1]-cs[-41])[1],0
    weight=2.**((np.arange(len(actions))-len(actions)+1)/20)
    yield 'decay',assignment((mismatch*weight[:,None,None]).sum(0))[1],0
    best=(loss,0,code)
    for split in range(20,len(actions)-19,4):
        old,_=assignment(cs[split])
        new,c=assignment(cs[-1]-cs[split])
        if old+new+12<best[0]: best=(old+new+12,split,c)
    yield 'cut',best[2],best[1]

def trial(seed,case,jitter=.2,noise=.2,extras=None):
    order,delay=world(seed)
    rng=np.random.default_rng(seed+60000)
    n=160
    shift=int(rng.integers(24,149))
    breaks={'stable':[], 'shift':[shift], 'repeat':[int(rng.integers(24,57)),
             int(rng.integers(64,101)),int(rng.integers(110,149))]}[case]
    regimes=np.searchsorted(breaks,np.arange(n),side='right')
    delays=1+(delay[None,:]-1+regimes[:,None])%3
    if extras and extras[0]=="individual":
        independent=np.random.default_rng(90000+seed)
        for start in breaks:
            delays[start:]=1+(delays[start:]-1+independent.integers(0,3,size=6))%3
    a=rng.integers(7,size=n)
    lags=schedule(a,delays,jitter,rng)
    obs=execute(a,order,lags)[:n+1].copy()
    obs[1:]^=(rng.random(n)<noise)*(1<<rng.integers(6,size=n))
    actions=rng.integers(7,size=(64,12))
    test_lags=[schedule(t,np.tile(delays[-1],(12,1)),jitter,rng) for t in actions]
    actual=np.stack([execute(t,order,d) for t,d in zip(actions,test_lags)])
    X=np.stack([features(np.r_[t,6,6,6]) for t in actions])
    inv=np.argsort(order)
    true=inv+6*(delays[-1,inv]-1)
    models=list(estimate(a,obs))
    if extras: models.extend(extras[1](a,obs))
    for method,code,cut in [*models,('known_base',true,0)]:
        state=np.bitwise_xor.accumulate(X[:,:,code]@(1<<np.arange(6)),axis=1)
        yield dict(seed=seed,case=case,jitter=jitter,method=method,cut=cut,
            age=n-breaks[-1] if breaks else n,
            mapping=int((code%6==inv).sum()),timing=int((code==true).sum()),
            endpoint=int((state[:,11]==actual[:,12]).sum()),
            settled=int((state[:,-1]==actual[:,-1]).sum()))

def report(path):
    from collections import defaultdict
    rows=defaultdict(list)
    for line in open(path):
        r=json.loads(line)
        rows[r['case'],r['method']].append(r)
    for key,g in rows.items():
        print(*key,*(sum(r[f] for r in g) for f in ['mapping','timing','endpoint','settled']),sum(bool(r['cut']) for r in g))
if __name__=='__main__':
    for seed in range(8201,8261):
        for case in ('stable','shift','repeat'):
            for r in trial(seed,case):print(json.dumps(r))

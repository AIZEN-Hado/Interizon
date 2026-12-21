"""Delayed response simulator. Several effects may land on the same step."""
import numpy as np
import json
from scipy.optimize import linear_sum_assignment
from collections import Counter

def world(seed):
    rng=np.random.default_rng(seed)
    return rng.permutation(6),rng.permutation([1,1,2,2,3,3])

def simulate(actions,order,delay,context=False):
    state=0
    states=[0]
    for t in range(len(actions)):
        delta=0
        for d in (1,2,3):
            if t<d: continue
            a=actions[t-d]
            if a==6 or delay[a]!=d: continue
            b=int(order[a])
            delta^=1<<b
            if context and state&(1<<((b+1)%6)):delta^=1<<((b+2)%6)
        state^=delta
        states.append(state)
    return np.array(states)

def features(actions):
    a=np.array(actions)
    hist=np.array([np.r_[np.full(d,6),a][:len(a)] for d in range(1,4)]).T
    return (hist[:,:,None]==np.arange(6)).reshape(len(a),18)

def changes(states):
    return ((np.bitwise_xor(states[1:],states[:-1])[:,None]>>np.arange(6))&1)

def fit(actions,states,mode):
    X=features(actions)
    Y=changes(states)
    if mode=="history":
        X=np.bitwise_xor.accumulate(X.astype(int),axis=0)
        Y=((states[1:,None]>>np.arange(6))&1)
    dist=(X[:,:,None]!=Y[:,None,:]).sum(axis=0)
    if mode=='independent':return dist.argmin(0)
    D=dist.reshape(3,6,6)
    if mode=='fixed':D=D[:1]
    rows,cols=linear_sum_assignment(D.min(axis=0))
    code=np.zeros(6,int)
    code[cols]=rows+6*D.argmin(axis=0)[rows,cols]
    return code

def transitions(actions,code):
    return features(actions)[:,code]@(1<<np.arange(6))

def trial(seed,n=160,noise=0.,context=False):
    order,delay=world(seed)
    rng=np.random.default_rng(71000+seed)
    train=rng.integers(7,size=n)
    s=simulate(train,order,delay,context)
    s[1:]^=(rng.random(n)<noise)*(1<<rng.integers(6,size=n))
    code_true=np.argsort(order)
    code_true+=6*(delay[code_true]-1)
    val=np.random.default_rng(80000+seed)
    tests=val.integers(7,size=(64,12))
    actual=np.array([simulate(a,order,delay,context) for a in tests])
    X=np.stack([features(a) for a in tests])
    for mode in ('fixed','independent','queue','history'):
        code=fit(train,s,mode)
        delta=X[:,:,code]@(1<<np.arange(6))
        predicted=np.bitwise_xor.accumulate(delta,axis=1)
        yield dict(seed=seed,mode=mode,n=n,noise=noise,context=context,
                   recovered=int((code==code_true).sum()),complete=int(np.array_equal(code,code_true)),
                   transition=int((delta==np.bitwise_xor(actual[:,1:],actual[:,:-1])).sum()),
                   endpoint=int((predicted[:,-1]==actual[:,-1]).sum()))
def bench(first,n,noise=0.,context=False):
    for seed in range(first,first+40):
        for r in trial(seed,n,noise,context):print(json.dumps(r))
def summary(path):
    from collections import defaultdict
    counts=defaultdict(Counter)
    for line in open(path):
        r=json.loads(line)
        counts[r['mode']].update({k:r[k] for k in ('recovered','complete','transition','endpoint')})
    print(path,dict(counts))
if __name__=='__main__':bench(7101,160)

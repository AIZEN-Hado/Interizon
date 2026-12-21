"""Finite intervention simulator. Posterior axes are trial, meaning, sensor orientation."""
import json
import numpy as np
from effect_bench import MEANINGS

M=len(MEANINGS)
# 4 settings x two readers. Zero is no effect, other outcomes encode channel and sign.
COST=np.repeat([1,2],4)
def kernel():
    p=np.empty((8,M,2,7))
    for a in range(8):
        for m,(topic,field,sign,role) in enumerate(MEANINGS):
            for flip in range(2):
                y=0
                if a%4==2*topic+role:
                    y=1+2*field+int((sign>0) ^ bool(flip and a<4))
                p[a,m,flip]=.06/6
                p[a,m,flip,y]=.94
    return p

P=kernel()
def entropy(x):
    return -(x*np.log2(np.maximum(x,1e-300))).sum(axis=-1)

def information(belief):
    # Conditional on each meaning, marginalize the nuisance orientation.
    mass=belief.sum(axis=2)
    conditional=belief/np.maximum(mass[:,:,None],1e-300)
    scores=[]
    for likelihood in P:
        q=conditional[:,:,0,None]*likelihood[:,0]+conditional[:,:,1,None]*likelihood[:,1]
        scores.append(entropy((q*mass[:,:,None]).sum(axis=1))-(mass*entropy(q)).sum(axis=1))
    return np.column_stack(scores)

def update(belief,a,y):
    posterior=belief*P[a,:,:,y]
    return posterior/posterior.sum(axis=(1,2),keepdims=True)

def choose(policy,belief,remaining,t,available,rng):
    valid=(COST<=remaining[:,None]) & (np.arange(8)<available)
    rows=np.arange(len(belief))
    if policy=='gain':
        scores=information(belief)/COST
    elif policy=='random':
        scores=rng.random(valid.shape)
    elif policy=='fixed':
        # One full cheap sweep followed by an independent sweep where affordable.
        scores=np.zeros(valid.shape)
        scores[:,t%4]=1
        if t>=4: scores[:,4+t%4]=2
    elif policy in ('target','reserve'):
        # Sweep the cheap settings once, then verify the current best guess.
        settings=np.array([2*u+r for u,_,_,r in MEANINGS])
        best=settings[belief.sum(axis=2).argmax(axis=1)]
        scores=np.zeros(valid.shape)
        scores[:,t%4]=1
        if t>=4:
            scores[rows,best]=2
            scores[rows,best+4]=3
        if policy=='reserve':
            scores[rows,best+4]=np.where(remaining==2,4,scores[rows,best+4])
    else: raise ValueError(policy)
    return np.where(valid,scores,-np.inf).argmax(axis=1)

def run(seed,scenario,policy,budget=10,repeats=10):
    rng=np.random.default_rng(seed)
    truth=np.repeat(np.arange(M),repeats)
    rng.shuffle(truth)
    rows=np.arange(len(truth))
    # Same potential observations for every policy at each step and setting.
    draws=rng.random((budget,len(rows),8))
    selection=np.random.default_rng(seed+100000)
    belief=np.full((len(rows),M,2),1/(2*M))
    remaining=np.full(len(rows),budget)
    used=np.zeros(len(rows),int)
    cdf=P.cumsum(axis=-1)
    for t in range(budget):
        if not remaining.any(): break
        live=remaining>0
        a=choose(policy,belief,remaining,t,4 if scenario=='single' else 8,selection)
        flipped=scenario in ('reversed','shared','single') or (scenario=='transient' and 2<=t<=5)
        # Shared fault reverses both readers. The agent assumes a reliable reference.
        observed=a%4 if scenario=='shared' else a
        y=(draws[t,rows,a,None]>cdf[observed,truth,int(flipped),:]).sum(axis=1)
        belief[live]=update(belief[live],a[live],y[live])
        remaining[live]-=COST[a[live]]
        used[live]+=(a[live]>=4)
    assert not remaining.any()
    prob=belief.sum(axis=2)
    pred=prob.argmax(axis=1)
    good=pred==truth
    accept=prob.max(axis=1)>=.99
    opposite=np.array([MEANINGS.index((u,f,-s,r)) for u,f,s,r in MEANINGS])
    return dict(seed=seed,condition=scenario,policy=policy,budget=budget,total=len(rows),
                correct=int(good.sum()),accepted=int(accept.sum()),wrong=int((accept&~good).sum()),
                opposite=int((pred==opposite[truth]).sum()),reference=int(used.sum()))

if __name__=='__main__':
    for seed in range(3101,3111):
        for scenario in ('stable','reversed','transient','shared','single'):
            for policy in ('random','fixed','target','gain'):
                print(json.dumps(run(seed,scenario,policy)),flush=True)

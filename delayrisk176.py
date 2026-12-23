"""Plan known one-toggle goals using posterior arrival probabilities."""
from functools import lru_cache
from itertools import permutations
import json

import numpy as np
from scipy.optimize import linear_sum_assignment

from delaybank140 import ARCHIVE,JITTER,PAST_PROBES,trace

SEEDS=range(17601,17633)
PROBES=18
DEADLINE=5
TEMP=1.25
NOMINAL=np.arange(1,4)

def posterior(bank,cost):
    # Mixture of cold mass and noisy retrieved episode profiles, conditionally independent by action.
    encouraged=np.arange(3)[None,:,None]==bank[:,None,:]
    contextual=np.where(encouraged,.7,.15)
    prior=np.concatenate((np.full((1,3,6),1/3),contextual),axis=0)
    component=np.r_[.5,np.full(len(bank),.5/len(bank))]
    evidence=np.exp(-(cost-cost.min(axis=0))/TEMP)
    updated=prior*evidence
    per_action=updated.sum(axis=1)
    component*=per_action.prod(axis=1)
    component/=component.sum()
    updated/=per_action[:,None,:]
    return component,updated

def cdfs(probs,jitter):
    actuated=(1-1.5*jitter)*probs+jitter/2
    return np.concatenate((np.zeros_like(probs[:,:1,:]),actuated.cumsum(axis=1)),axis=1)

@lru_cache
def permute(ids):
    return np.array(list(permutations(ids)),int)

def schedule_options(ids,weight,distribution,raw,jitter,deadline):
    ids=np.asarray(ids)
    limits=(deadline-np.arange(len(ids))).clip(0,3)
    major=(weight[:,None,None]*distribution).sum(axis=0)
    mean=NOMINAL@major
    cdf=cdfs(distribution,jitter)
    marginal=(weight[:,None,None]*cdf).sum(axis=0)
    matrix=marginal[limits[:,None],ids[None,:]]
    slots,assigned=linear_sum_assignment(-np.log(np.maximum(1e-15,matrix)))
    candidate=permute(tuple(ids))
    comp=cdf[:,limits[None,:],candidate].prod(axis=2)
    scores=weight@comp
    joint_index=int(scores.argmax())
    if not np.any(scores):
        joint_index=0
    return {
        'cold_mode':ids[np.argsort(-raw.argmin(axis=0)[ids],kind='stable')],
        'posterior_mode':ids[np.argsort(-major.argmax(axis=0)[ids],kind='stable')],
        'posterior_mean':ids[np.argsort(-mean[ids],kind='stable')],
        'marginal_assignment':ids[assigned[np.argsort(slots)]],
        'joint_assignment':candidate[joint_index],
    }

def world(seed,scenario_fn=None,deadline=DEADLINE,probes=PROBES,jitter=JITTER):
    rng=np.random.default_rng(seed)
    owner=rng.permutation(6)
    protos=np.stack([rng.permutation([1,1,2,2,3,3]) for _ in range(3)])
    bank=np.stack([trace(rng,PAST_PROBES,protos[i%3],owner).argmin(axis=0)
                   for i in range(ARCHIVE)])
    partial=protos[0].copy()
    change=rng.choice(6,2,replace=False)
    partial[change]=1+partial[change]%3
    fresh=rng.integers(1,4,6)
    while any(np.count_nonzero(fresh!=p)<3 for p in protos):
        fresh=rng.integers(1,4,6)
    cases=[('recent',protos[-1]),('recurrent',protos[0]),('partial',partial),('novel',fresh)]
    for name,truth in cases:
        raw=trace(rng,probes,truth,owner) if scenario_fn is None else scenario_fn(rng,truth,owner,probes,protos[-1])
        post=posterior(bank,raw)
        timers=(rng.random((64,6))<jitter)*rng.integers(1,3,(64,6))
        deadlines={}
        for goal in range(1,64):
            ids=tuple(i for i,b in enumerate(owner) if goal&(1<<b))
            for method,issued in schedule_options(ids,*post,raw,jitter,deadline).items():
                actual=1+(truth[issued]-1+timers[goal,issued])%3
                hit=np.all(actual+np.arange(len(issued))<=deadline)
                deadlines[method]=deadlines.get(method,0)+int(hit)
        yield dict(seed=seed,scenario=name,deadline=deadline,probes=probes,successes=deadlines)

def run():
    return [r for seed in SEEDS for r in world(seed)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

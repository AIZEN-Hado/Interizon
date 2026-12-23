"""Generalize onset search to late partial and novel changes."""
import json
import numpy as np

from delaybank140 import ARCHIVE,JITTER,NOISE,PAST_PROBES,deadlines,runout,trace
from delaybudget151 import estimates
from jitter import execute,schedule
from lag import changes

SEEDS=range(15201,15233)
BUDGETS=(30,48)

def world(seed):
    rng=np.random.default_rng(seed)
    baseline=rng.permutation([1,1,2,2,3,3])
    histories=[baseline,rng.permutation(baseline),rng.permutation(baseline)]
    owner=rng.permutation(6)
    bank=np.stack([trace(rng,PAST_PROBES,histories[i%3],owner).argmin(axis=0)
                   for i in range(ARCHIVE)])
    partial=baseline.copy()
    indices=rng.choice(6,2,replace=False)
    partial[indices]=1+partial[indices]%3
    novel=rng.integers(1,4,6)
    while any(np.count_nonzero(novel!=x)<3 for x in histories):
        novel=rng.integers(1,4,6)
    cutoff=int(rng.integers(20,26))
    size=max(BUDGETS)
    actions=np.concatenate([rng.permutation(7) for _ in range(7)])[:size]
    tests=rng.integers(0,7,(64,12))
    noise=(rng.random((64,6))<JITTER)*rng.integers(1,3,(64,6))
    inputs=int(rng.integers(0,2**32))
    sensor=int(rng.integers(0,2**32))
    for scenario,target in [('stable',baseline),('partial',partial),('novel',novel)]:
        lag=np.tile(baseline,(size,1))
        lag[cutoff:]=target
        states=execute(actions,owner,schedule(actions,lag,JITTER,np.random.default_rng(inputs)))[:size+1]
        read_rng=np.random.default_rng(sensor)
        states[1:]^=(read_rng.random(size)<NOISE)*(1<<read_rng.integers(0,6,size))
        observed=changes(states)[:,owner]
        evaluation=[schedule(t,np.tile(target,(12,1)),JITTER,rng) for t in tests]
        for n in BUDGETS:
            choices=estimates(bank,actions[:n],observed[:n],0 if scenario=='stable' else cutoff,
                              cuts=tuple(range(6,n-3)),penalties=(0,2,4))
            for name,fit,predicted_cut in choices:
                score=runout(tests,owner,evaluation,fit)
                timing=deadlines(owner,target,fit,noise)
                assert score['settled']==64 and timing['goal_settled']==63
                yield dict(seed=seed,scenario=scenario,budget=n,method=name,
                           detected=int(predicted_cut),truth=0 if scenario=='stable' else cutoff,
                           endpoint=score['endpoint'],deadline=timing['deadline'])

def run():
    return [r for seed in SEEDS for r in world(seed)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

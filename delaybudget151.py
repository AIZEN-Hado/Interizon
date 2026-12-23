"""Paired-prefix probe-budget and onset penalty ablation."""
import json
import numpy as np

from delaybank140 import (ARCHIVE,JITTER,NOISE,PAST_PROBES,deadlines,policies,
                          runout,trace)
from delaygate141 import gate
from delaysplit143 import response
from jitter import execute,schedule
from lag import changes

SEEDS=range(15101,15133)
BUDGETS=(18,30,48)
CUTS=tuple(range(6,13))
EDIT=1

def estimates(bank,actions,obs,truth_cut,cuts=CUTS,penalties=(0,2)):
    whole=(response(actions)!=obs[:,None,:]).sum(axis=0)
    part=(response(actions)!=obs[:,None,:])[len(actions)//2:].sum(axis=0)
    yield 'full_gate',dict(gate(bank,whole))['gated'],0
    yield 'suffix_pooled',dict(policies(bank,part))['pooled'],len(actions)//2
    yield 'suffix_cold',part.argmin(axis=0),len(actions)//2
    null=whole.min(axis=0).sum()
    idx=np.arange(len(actions))
    bits=np.arange(6)
    candidates={}
    for cut in cuts:
        left=response(np.where(idx<cut,actions,6))
        right=response(np.where(idx>=cut,actions,6))
        best=None
        for prior in np.unique(bank,axis=0):
            residual=obs^left[:,prior,bits]
            costs=(right!=residual[:,None,:]).sum(axis=0)+EDIT*(bits[:3,None]!=prior)
            new=costs.argmin(axis=0)
            score=costs[new,bits].sum()
            if best is None or score<best[0]:
                best=(score,new)
        candidates[cut]=best
    chosen=min(cuts,key=lambda t:(candidates[t][0],t))
    for penalty in penalties:
        best,model=candidates[chosen]
        if best+penalty<null:
            yield f'issue_p{penalty}',model,chosen
        else:
            yield f'issue_p{penalty}',dict(gate(bank,whole))['gated'],0
    if truth_cut:
        yield 'oracle_cut',candidates[truth_cut][1],truth_cut
    else:
        yield 'oracle_cut',dict(gate(bank,whole))['gated'],0

def world(seed):
    rng=np.random.default_rng(seed)
    owner=rng.permutation(6)
    profiles=np.stack([rng.permutation([1,1,2,2,3,3]) for _ in range(3)])
    bank=np.stack([trace(rng,PAST_PROBES,profiles[i%3],owner).argmin(axis=0)
                   for i in range(ARCHIVE)])
    stable=profiles[0]
    new=rng.integers(1,4,6)
    while any(np.count_nonzero(new!=p)<3 for p in profiles):
        new=rng.integers(1,4,6)
    cut=int(rng.integers(7,12))
    schedule_seed=int(rng.integers(0,2**32))
    observed_seed=int(rng.integers(0,2**32))
    horizon=max(BUDGETS)
    traces={'random':rng.integers(0,7,horizon),
            'balanced':np.concatenate([rng.permutation(7) for _ in range(7)])[:horizon]}
    tests=rng.integers(0,7,(64,12))
    p_noise=(rng.random((64,6))<JITTER)*rng.integers(1,3,(64,6))
    for mode,tail in [('stable',stable),('novel',new)]:
        durations=np.tile(stable,(horizon,1))
        durations[cut:]=tail
        truth=[schedule(t,np.tile(tail,(12,1)),JITTER,rng) for t in tests]
        for design,actions in traces.items():
            lags=schedule(actions,durations,JITTER,np.random.default_rng(schedule_seed))
            noisy=execute(actions,owner,lags)[:horizon+1]
            n_rng=np.random.default_rng(observed_seed)
            noisy[1:]^=(n_rng.random(horizon)<NOISE)*(1<<n_rng.integers(0,6,horizon))
            obs=changes(noisy)[:,owner]
            for budget in BUDGETS:
                for method,fit,det in estimates(bank,actions[:budget],obs[:budget],
                                               cut if mode=='novel' else 0):
                    perf=runout(tests,owner,truth,fit)
                    plan=deadlines(owner,tail,fit,p_noise)
                    assert perf['settled']==64 and plan['goal_settled']==63
                    yield dict(seed=seed,scenario=mode,design=design,budget=budget,
                               method=method,detected=int(det),cut=cut if mode=='novel' else 0,
                               endpoint=perf['endpoint'],deadline=plan['deadline'])

def run():
    return [r for seed in SEEDS for r in world(seed)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

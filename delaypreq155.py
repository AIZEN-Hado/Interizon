"""Evaluate an online forecast-based selector for delayed memory regimes."""
import json
from collections import Counter
import numpy as np

from delaybank140 import ARCHIVE, JITTER, NOISE, PAST_PROBES, deadlines, runout, trace
from delaybudget151 import estimates
from delaysplit143 import response
from jitter import execute,schedule
from lag import changes

SEEDS=range(15501,15533)
BUDGETS=(30,48)
WINDOW=8
METHODS=('full_gate','suffix_pooled','suffix_cold','issue_p2','issue_p0')

def fits(bank, actions, obs):
    horizon=len(actions)
    return {m:(fit,cut) for m,fit,cut in estimates(
        bank,actions,obs,0,cuts=range(6,horizon-3)) if m in METHODS}

def selection(bank, actions, obs, final, window):
    losses=Counter({m:0 for m in METHODS})
    features=response(actions)
    for t in range(len(actions)-window,len(actions)):
        # Predict response t using only observations through response t-1.
        # Features at t require only commands issued before response t.
        for name,(fit,_) in fits(bank,actions[:t],obs[:t]).items():
            predicted=features[t,fit,np.arange(6)]
            losses[name]+=int(np.count_nonzero(predicted!=obs[t]))
    name=min(METHODS,key=lambda m:(losses[m],METHODS.index(m)))
    return final[name],name,int(min(losses.values()))

def world(seed,extension=None):
    rng=np.random.default_rng(seed)
    owner=rng.permutation(6)
    original=rng.permutation([1,1,2,2,3,3])
    second=rng.permutation(original)
    third=rng.permutation(original)
    past=(original,second,third)
    bank=np.stack([trace(rng,PAST_PROBES,past[i%3],owner).argmin(axis=0)
                   for i in range(ARCHIVE)])
    new=rng.integers(1,4,6)
    while any(np.count_nonzero(new!=x)<3 for x in past):
        new=rng.integers(1,4,6)
    horizon=max(BUDGETS)
    actions=np.concatenate([rng.permutation(7) for _ in range(7)])[:horizon]
    arrival_seed=int(rng.integers(0,2**31))
    observer_seed=int(rng.integers(0,2**31))
    first=int(rng.integers(14,19))
    last=int(rng.integers(21,26))
    test=rng.integers(0,7,(64,12))
    jitter=(rng.random((64,6))<JITTER)*rng.integers(1,3,(64,6))
    for name,regime in [('stable',original),('novel',new),('returning',original)]:
        timetable=np.tile(original,(horizon,1))
        if name!='stable':
            timetable[first:]=new
        if name=='returning':
            timetable[last:]=original
        observed=execute(actions,owner,schedule(actions,timetable,JITTER,
                                                 np.random.default_rng(arrival_seed)))[:horizon+1]
        noise=np.random.default_rng(observer_seed)
        observed[1:]^=(noise.random(horizon)<NOISE)*(1<<noise.integers(0,6,horizon))
        observations=changes(observed)[:,owner]
        held=[schedule(a,np.tile(regime,(12,1)),JITTER,rng) for a in test]
        for n in BUDGETS:
            final=fits(bank,actions[:n],observations[:n])
            choices={m:(fit,cut,m,0) for m,(fit,cut) in final.items()}
            for k in (4,WINDOW):
                (fit,cut),picked,loss=selection(bank,actions[:n],observations[:n],final,k)
                choices[f'preq{k}']=fit,cut,picked,loss
            if extension is not None:
                choices.update(extension(bank,actions[:n],observations[:n],final))
            for method,(fit,cut,selected,loss) in choices.items():
                score=runout(test,owner,held,fit)
                plan=deadlines(owner,regime,fit,jitter)
                assert score['settled']==64 and plan['goal_settled']==63
                yield dict(seed=seed,scenario=name,budget=n,method=method,chosen=selected,
                           observed_loss=loss,split=int(cut),endpoint=score['endpoint'],
                           deadline=plan['deadline'])

def run():
    return [r for seed in SEEDS for r in world(seed)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

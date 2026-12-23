"""Test active probe transfer with two unknown guards and one unknown delay."""
from collections import Counter
import itertools
import json
import random

from coupled185 import IDLE,MODES,World,event,paths
from coupled186 import simulate
from hidden190 import Fit,combined
from probe191 import choose

SEEDS=range(19207,19231)
BUDGET=24

def fit(models,truth,start,moves,damage,method):
    predicted=[(start,()) for _ in models]
    state=(start,())
    losses=[0]*len(models)
    for tick in range(BUDGET):
        if method=='active':
            probe=choose(models,predicted,losses)
        elif method=='isolated':
            probe=(tick//3)%IDLE if tick%3==0 else IDLE
        else:
            probe=moves[tick]
        state=event(truth.world,truth.mode,state,probe)
        predicted=[event(m.world,m.mode,cur,probe) for m,cur in zip(models,predicted,strict=True)]
        observed=state[0]^damage[tick]
        losses=[v+(b[0]^observed).bit_count() for v,b in zip(losses,predicted,strict=True)]
    minimum=min(losses)
    return tuple(m for m,length in zip(models,losses,strict=True) if length<=minimum+2)

def trial(seed):
    rng=random.Random(seed)
    sides=tuple(rng.choice([j for j in range(IDLE) if j!=a]) for a in range(IDLE))
    guards=tuple(tuple(j for j in range(IDLE) if j not in (a,sides[a])) for a in range(IDLE))
    hidden=set(rng.sample(range(IDLE),2))
    candidate_guards=list(itertools.product(*(g if j in hidden else (rng.choice(g),)
                                              for j,g in enumerate(guards))))
    lag=[rng.randrange(1,3) for _ in sides]
    unknown_lag=rng.randrange(IDLE)
    models=[]
    for g,delay,clock in itertools.product(candidate_guards,(1,2),MODES):
        l=tuple(delay if j==unknown_lag else x for j,x in enumerate(lag))
        models.append(Fit(World(l,sides,g),clock))
    assert len(set(models))==128
    truth=rng.choice(models)
    start=rng.randrange(16)
    moves=[rng.randrange(5) for _ in range(BUDGET)]
    damage=[0]*BUDGET
    for pos in (rng.randrange(3,7),rng.randrange(14,18)):
        damage[pos:pos+3]=[1<<rng.randrange(4)]*3
    sampled=[]
    for i in rng.sample(range(16),2):
        goals=[g for g,p in paths(truth.world,truth.mode,i).items() if 4<=len(p)<=7]
        rng.shuffle(goals)
        sampled.append((i,goals[:4]))
    for arm in ('random','isolated','active'):
        candidates=fit(models,truth,start,moves,damage,arm)
        counts=Counter(n=sum(len(x) for _,x in sampled),models=len(candidates),
                       containment=truth in candidates)
        for initial,goals in sampled:
            known,cut=combined(candidates,initial)
            counts['truncated']+=cut
            for goal in goals:
                if goal in known:
                    actual=simulate(truth.world,truth.mode,initial,known[goal])==(goal,())
                    counts.update(planned=1,solved=int(actual),failed=int(not actual))
                    assert actual or truth not in candidates
        yield dict(seed=seed,method=arm,scores=counts)

def run():
    return [r for seed in SEEDS for r in trial(seed)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

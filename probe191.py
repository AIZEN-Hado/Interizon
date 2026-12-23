"""Learn hidden guard/timing state with equal-budget active and fixed probes."""
from collections import Counter
from dataclasses import replace
import json
import random

from coupled185 import IDLE,MODES,World,event,paths
from coupled186 import simulate
from hidden190 import Fit,combined

SEEDS=range(19111,19135)
N=20
ACTIONS=range(IDLE+1)
PREDICTION_HORIZON=3

def signature(model,board,action):
    vals=[]
    for probe in (action,)+(IDLE,)*(PREDICTION_HORIZON-1):
        board=event(model.world,model.mode,board,probe)
        vals.append(board[0])
    return tuple(vals)

def choose(models,boards,costs):
    smallest=min(costs)
    weights=[2.**(-(v-smallest)/2) for v in costs]
    def objective(action):
        outcomes=Counter()
        for m,b,w in zip(models,boards,weights,strict=True):
            outcomes[signature(m,b,action)]+=w
        # Gini separation between possible observations; common denominator.
        return (-sum(p*p for p in outcomes.values()),action!=IDLE,-action)
    return max(ACTIONS,key=objective)

def rollout(models,truth,initial,mode,random_stream,noise):
    boards=[(initial,()) for _ in models]
    real=(initial,())
    cumulative=[0]*len(models)
    for t in range(N):
        issue=choose(models,boards,cumulative) if mode=='active' else (
            t%(IDLE+1) if mode=='round_robin' else random_stream[t])
        real=event(truth.world,truth.mode,real,issue)
        boards=[event(m.world,m.mode,previous,issue) for m,previous in zip(models,boards,strict=True)]
        observed=real[0]^noise[t]
        cumulative=[old+(candidate[0]^observed).bit_count()
                    for old,candidate in zip(cumulative,boards,strict=True)]
    shortest=min(cumulative)
    return tuple(m for m,l in zip(models,cumulative,strict=True) if l<=shortest+2)

def case(seed):
    rng=random.Random(seed)
    sides=tuple(rng.choice([j for j in range(4) if j!=a]) for a in range(4))
    guards=tuple(rng.choice([j for j in range(4) if j not in (a,sides[a])]) for a in range(4))
    first=World(tuple(rng.randrange(1,3) for _ in range(4)),sides,guards)
    altered=rng.randrange(4)
    alt=next(g for g in range(4) if g not in (altered,sides[altered],guards[altered]))
    second=replace(first,guard=tuple(alt if i==altered else g for i,g in enumerate(guards)))
    models=tuple(Fit(w,clock) for w in (first,second) for clock in MODES)
    truth=rng.choice(models)
    initial=rng.randrange(16)
    random_stream=[rng.randrange(5) for _ in range(N)]
    sensors=[0]*N
    burst=rng.randrange(4,15)
    sensors[burst:burst+3]=[1<<rng.randrange(4)]*3
    goals=[]
    for state in rng.sample(range(16),2):
        options=[goal for goal,route in paths(truth.world,truth.mode,state).items() if 4<=len(route)<=7]
        rng.shuffle(options)
        goals.append((state,options[:4]))
    for mode in ('random','round_robin','active'):
        fitted=rollout(models,truth,initial,mode,random_stream,sensors)
        counts=Counter(n=sum(len(g) for _,g in goals),truth_kept=truth in fitted,models=len(fitted))
        for start,targets in goals:
            routes,clipped=combined(fitted,start)
            counts['truncated']+=clipped
            for g in targets:
                if g in routes:
                    result=simulate(truth.world,truth.mode,start,routes[g])==(g,())
                    counts.update(planned=1,solved=result,failed=not result)
                    if truth in fitted:
                        assert result
        yield dict(seed=seed,method=mode,scores=counts)

def run():
    return [row for seed in SEEDS for row in case(seed)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

"""Late-regime uncertainty and deadline success with fixed evidence windows."""
import json
import numpy as np

from delaybank140 import ARCHIVE,JITTER,NOISE,PAST_PROBES,trace
from delaymix177 import policies
from delayrisk176 import TEMP,posterior
from delaysplit143 import response
from jitter import execute,schedule
from lag import changes

SEEDS=range(17813,17845)
N=48
CUTS=(12,24)

def cold(cost):
    weight=np.array([1.])
    p=np.exp(-(cost-cost.min(axis=0))/TEMP)
    p/=p.sum(axis=0)
    return weight,p[None,:,:]

def world(seed,shift_clocks=0,diagnostic=False):
    rng=np.random.default_rng(seed)
    owners=rng.permutation(6)
    stable=rng.permutation([1,1,2,2,3,3])
    old=(stable,rng.permutation(stable),rng.permutation(stable))
    bank=np.stack([trace(rng,PAST_PROBES,old[i%3],owners).argmin(axis=0)
                   for i in range(ARCHIVE)])
    fresh=rng.integers(1,4,6)
    while any(np.count_nonzero(fresh!=o)<3 for o in old):
        fresh=rng.integers(1,4,6)
    shift=int(rng.integers(18,23))
    back=int(rng.integers(34,39))
    issues=np.concatenate([rng.permutation(7) for _ in range(7)])[:N]
    clocks=rng.integers(3,8,(64,6))+shift_clocks
    planned_jitter=(rng.random((64,6))<JITTER)*rng.integers(1,3,(64,6))
    schedule_seed=int(rng.integers(0,2**32))
    sensor_seed=int(rng.integers(0,2**32))
    for scenario,lag in [('stable',stable),('novel',fresh),('return',stable)]:
        timings=np.tile(stable,(N,1))
        if scenario!='stable':
            timings[shift:]=fresh
        if scenario=='return':
            timings[back:]=stable
        actual=execute(issues,owners,schedule(issues,timings,JITTER,
                                              np.random.default_rng(schedule_seed)))[:N+1]
        sensor=np.random.default_rng(sensor_seed)
        actual[1:]^=(sensor.random(N)<NOISE)*(1<<sensor.integers(0,6,N))
        errors=response(issues)!=changes(actual)[:,owners][:,None,:]
        budget={f'archive_{n}':posterior(bank,errors[-n:].sum(axis=0)) for n in (*CUTS,N)}
        budget['cold_12']=cold(errors[-12:].sum(axis=0))
        # Three arrivals may still be in flight from the previous regime.
        start=0 if scenario=='stable' else (shift if scenario=='novel' else back)+3
        budget['oracle_clean']=posterior(bank,errors[start:].sum(axis=0))
        if diagnostic:
            ideal=np.zeros((1,3,6))
            ideal[0,lag-1,np.arange(6)]=1.
            budget['known_lags']=np.array([1.]),ideal
        counts={}
        for name,(weight,probs) in budget.items():
            total=0
            for goal in range(1,64):
                required=tuple(i for i,b in enumerate(owners) if goal&(1<<b))
                slots=policies(required,clocks[goal],weight,probs)['marginal']
                durations=1+(lag[slots]-1+planned_jitter[goal,slots])%3
                total+=int(np.all(durations+np.arange(len(slots))<=clocks[goal,slots]))
            counts[name]=total
        yield dict(seed=seed,scenario=scenario,cut=0 if scenario=='stable' else shift,
                   returned=back if scenario=='return' else 0,successes=counts)

def run():
    return [r for seed in SEEDS for r in world(seed)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

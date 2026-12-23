"""Compare clock-independent waiting with invariant search under noisy sensing."""
from collections import deque
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from coupled185 import IDLE,MODES,World,fit_archive,losses,paths,trace
from coupled186 import invariant_plans,simulate

SEEDS=range(18711,18739)
OBS=26
PASS=.10

def serialized(world,start):
    queue=deque([(start,())])
    answer={}
    while queue:
        state,plan=queue.popleft()
        if state in answer and len(answer[state])<=len(plan):
            continue
        answer[state]=plan
        for a in range(IDLE):
            edge=(a,)+(IDLE,)*world.lag[a]
            if len(plan)+len(edge)<=7:
                end,empty=simulate(world,0,state,edge)
                alternate=simulate(world,15,state,edge)
                assert not empty and alternate==(end,())
                queue.append((end,plan+edge))
    return answer

def trial(seed,path):
    rng=random.Random(seed)
    side=tuple(rng.choice([j for j in range(4) if j!=a]) for a in range(4))
    guard=tuple(rng.choice([j for j in range(4) if j not in (a,side[a])]) for a in range(4))
    world=World(tuple(rng.randrange(1,3) for _ in range(4)),side,guard)
    source=rng.randrange(16)
    prior=fit_archive(path,world,rng,source)
    modes=(('return',source),('shift',source^(1<<rng.randrange(4))),('inverted',15^source))
    for scenario,truth in modes:
        actions=[rng.randrange(5) for _ in range(OBS)]
        real=trace(world,truth,rng.randrange(16),actions)
        corrupted=[real[0]]+[q^(1<<rng.randrange(4) if rng.random()<PASS else 0) for q in real[1:]]
        starts=[]
        for start in rng.sample(range(16),3):
            correct=paths(world,truth,start)
            goals=[g for g,p in correct.items() if 4<=len(p)<=7]
            rng.shuffle(goals)
            starts.append((start,goals[:6]))
        for setting,trace_states in [('clean',real),('noisy',corrupted)]:
            cost=losses(world,actions,trace_states)
            minimum=min(cost.values())
            consistent=tuple(m for m in MODES if cost[m]==minimum)
            widened=tuple(m for m in MODES if cost[m]<=minimum+2)
            chosen=min(consistent,key=lambda m:((m^prior).bit_count(),m))
            rows={m:dict(n=0,planned=0,solved=0,steps=0) for m in
                  ('serialized','single','invariant','widened')}
            truncated=0
            for start,goals in starts:
                direct=paths(world,chosen,start)
                joint,cut=invariant_plans(world,consistent,start)
                larger,cut2=invariant_plans(world,widened,start)
                truncated+=int(cut)+int(cut2)
                waiting=serialized(world,start)
                for key,pool in [('serialized',waiting),('single',direct),('invariant',joint),('widened',larger)]:
                    for target in goals:
                        rows[key]['n']+=1
                        if target in pool:
                            plan=pool[target]
                            actual=simulate(world,truth,start,plan)
                            rows[key]['planned']+=1
                            rows[key]['solved']+=int(actual==(target,()))
                            rows[key]['steps']+=len(plan)
                            if key=='serialized' or setting=='clean' and key in ('invariant','widened'):
                                assert actual==(target,())
            yield dict(seed=seed,scenario=scenario,setting=setting,truncated=truncated,
                       correct_min=truth in consistent,correct_widened=truth in widened,methods=rows)

def run():
    with TemporaryDirectory() as root:
        return [row for seed in SEEDS for row in trial(seed,Path(root)/f'{seed}.sqlite')]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

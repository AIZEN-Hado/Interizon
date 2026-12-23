"""Plan under unknown guard assignment and clustered sensor errors."""
from collections import deque
from dataclasses import dataclass,replace
import json
import random
from typing import NamedTuple

from coupled185 import IDLE,MODES,World,event,losses,paths,trace
from coupled186 import simulate
from coupled187 import serialized

SEEDS=range(19011,19043)
BUDGET=24
LIMIT=3800
HORIZON=7

@dataclass(frozen=True)
class Fit:
    world:World
    mode:int

def combined(cases,start):
    board=tuple((start,()) for _ in cases)
    frontier=deque([(board,())])
    visited={board}
    solutions={}
    truncated=False
    while frontier:
        state,seq=frontier.popleft()
        if not state[0][1] and all(s==state[0] for s in state):
            solutions.setdefault(state[0][0],seq)
        if len(seq)==HORIZON:
            continue
        for act in range(IDLE+1):
            nxt=tuple(event(model.world,model.mode,old,act)
                      for model,old in zip(cases,state,strict=True))
            if nxt not in visited:
                if len(visited)>=LIMIT:
                    truncated=True
                    continue
                visited.add(nxt)
                frontier.append((nxt,seq+(act,)))
    return solutions,truncated

def trial(seed):
    rng=random.Random(seed)
    side=tuple(rng.choice([j for j in range(4) if j!=a]) for a in range(4))
    guards=tuple(rng.choice([j for j in range(4) if j not in (a,side[a])]) for a in range(4))
    original=World(tuple(rng.randrange(1,3) for _ in range(4)),side,guards)
    channel=rng.randrange(4)
    other=next(g for g in range(4) if g not in (channel,side[channel],guards[channel]))
    new=replace(original,guard=tuple(other if i==channel else g for i,g in enumerate(guards)))
    old_clock=rng.randrange(16)
    new_clock=old_clock^(1<<rng.randrange(4))
    for family,truth in [('stable',Fit(original,old_clock)),('drift',Fit(new,new_clock))]:
        seq=[rng.randrange(5) for _ in range(BUDGET)]
        states=trace(truth.world,truth.mode,rng.randrange(16),seq)
        noisy=states[:]
        start=rng.randrange(4,16)
        error=1<<rng.randrange(4)
        for t in range(start,start+4):
            noisy[t]^=error
        costs={Fit(w,m):v for w in (original,new) for m,v in losses(w,seq,noisy).items()}
        best=min(costs.values())
        core=tuple(f for f,c in costs.items() if c==best)
        wider=tuple(f for f,c in costs.items() if c<=best+2)
        one=min(core,key=lambda f:((f.mode^old_clock).bit_count(),f.world!=original,f.mode))
        archive=min((m for m in costs if m.world==original),
                    key=lambda f:(costs[f],(f.mode^old_clock).bit_count(),f.mode))
        known=min((m for m in costs if m.world==truth.world),
                  key=lambda f:(costs[f],(f.mode^old_clock).bit_count(),f.mode))
        metrics={k:dict(n=0,planned=0,solved=0,steps=0) for k in
                 ('archived_guard','hidden_guard','oracle_guard','waiting','core','widened')}
        truncations=0
        for initial in rng.sample(range(16),3):
            goals=[goal for goal,route in paths(truth.world,truth.mode,initial).items()
                   if 4<=len(route)<=HORIZON]
            rng.shuffle(goals)
            queued,clipped=combined(core,initial)
            robust,clamped=combined(wider,initial)
            truncations+=clipped+clamped
            base={'archived_guard':paths(archive.world,archive.mode,initial),
                  'hidden_guard':paths(one.world,one.mode,initial),
                  'oracle_guard':paths(known.world,known.mode,initial),
                  'waiting':serialized(one.world,initial),
                  'core':queued,'widened':robust}
            for name,planmap in base.items():
                for goal in goals[:6]:
                    metrics[name]['n']+=1
                    if route:=planmap.get(goal):
                        metrics[name]['planned']+=1
                        correct=simulate(truth.world,truth.mode,initial,route)==(goal,())
                        metrics[name]['solved']+=int(correct)
                        metrics[name]['steps']+=len(route)
                        if (name=='core' and truth in core) or (name=='widened' and truth in wider):
                            assert correct
        yield dict(seed=seed,family=family,core_contains=truth in core,wider_contains=truth in wider,
                   hidden_guard_correct=one.world==truth.world,truncations=truncations,metrics=metrics)

def run():
    return [row for seed in SEEDS for row in trial(seed)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

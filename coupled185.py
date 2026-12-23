"""Learn issue-versus-arrival guard timing; plan over unsettled queues."""
from collections import deque
from dataclasses import dataclass
import json
from pathlib import Path
import random
import sqlite3
from tempfile import TemporaryDirectory

SEEDS=range(18501,18541)
IDLE=4
MODES=range(16)
OBSERVATIONS=26

@dataclass(frozen=True)
class World:
    lag:tuple
    side:tuple
    guard:tuple

def event(world,mode,board,action):
    state,queue=board
    output=state
    pending=[]
    for left,who,original in queue:
        if left==0:
            output^=1<<who
            value=(state>>world.guard[who]&1) if mode>>who&1 else original
            if value:
                output^=1<<world.side[who]
        else:
            pending.append((left-1,who,original))
    if action!=IDLE:
        pending.append((world.lag[action]-1,action,state>>world.guard[action]&1))
    return output,tuple(pending)

def trace(world,mode,initial,run):
    stack=(initial,())
    states=[initial]
    for action in run:
        stack=event(world,mode,stack,action)
        states.append(stack[0])
    return states

def losses(world,actions,states):
    loss={}
    for candidate in MODES:
        prev=(states[0],())
        mismatches=0
        for i,action in enumerate(actions):
            prediction,queue=event(world,candidate,prev,action)
            mismatches+=(prediction^states[i+1]).bit_count()
            prev=(states[i+1],queue)
        loss[candidate]=mismatches
    return loss

def paths(world,mode,initial,max_moves=7):
    queue=deque([((initial,()),())])
    seen={(initial,())}
    answers={}
    while queue:
        state,plan=queue.popleft()
        if not state[1]:
            answers.setdefault(state[0],plan)
        if len(plan)>=max_moves:
            continue
        for action in range(IDLE+1):
            after=event(world,mode,state,action)
            if after not in seen:
                seen.add(after)
                queue.append((after,plan+(action,)))
    return answers

def fit_archive(path,world,rng,original):
    issued=[rng.randrange(IDLE+1) for _ in range(90)]
    readings=trace(world,original,rng.randrange(16),issued)
    votes=losses(world,issued,readings)
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE timing(mode INTEGER PRIMARY KEY, errors INTEGER)')
        db.executemany('INSERT INTO timing VALUES(?,?)',tuple(votes.items()))
    db.close()
    with sqlite3.connect(path) as db:
        selected=db.execute('SELECT mode FROM timing ORDER BY errors,mode LIMIT 1').fetchone()[0]
    db.close()
    return selected

def world(seed,path):
    rng=random.Random(seed)
    side=tuple(rng.choice([j for j in range(4) if j!=a]) for a in range(4))
    g=tuple(rng.choice([j for j in range(4) if j not in (a,side[a])]) for a in range(4))
    w=World(tuple(rng.randrange(1,3) for _ in range(4)),side,g)
    base=rng.randrange(16)
    archived=fit_archive(path,w,rng,base)
    altered=base^(1<<rng.randrange(4))
    novel=15^base
    for name,actual in [('return',base),('partial',altered),('new',novel)]:
        issues=[rng.randrange(IDLE+1) for _ in range(OBSERVATIONS)]
        observation=trace(w,actual,rng.randrange(16),issues)
        error=losses(w,issues,observation)
        methods={
            'global':min((0,15),key=error.__getitem__),
            'archive':archived,
            'cold':min(MODES,key=error.__getitem__),
            'archive_edit':min(MODES,key=lambda mode:(error[mode]+.75*(mode^archived).bit_count(),mode)),
        }
        outcomes={key:dict(n=0,solved=0,exact_mode=int(mode==actual)) for key,mode in methods.items()}
        for initial in rng.sample(range(16),4):
            targets=[state for state,path in paths(w,actual,initial).items() if 4<=len(path)<=7]
            rng.shuffle(targets)
            for name2,estimate in methods.items():
                routes=paths(w,estimate,initial)
                for target in targets[:6]:
                    outcomes[name2]['n']+=1
                    if target not in routes:
                        continue
                    state=(initial,())
                    for action in routes[target]:
                        state=event(w,actual,state,action)
                    outcomes[name2]['solved']+=int(state==(target,()))
        yield dict(seed=seed,scenario=name,methods=outcomes)

def run():
    with TemporaryDirectory() as root:
        return [r for seed in SEEDS for r in world(seed,Path(root)/f'{seed}.sqlite')]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

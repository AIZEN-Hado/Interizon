"""Zero-residual archive preference and queue-robust multi-step plans."""
from collections import deque
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from coupled185 import IDLE,MODES,World,event,fit_archive,losses,paths,trace

SEEDS=range(18601,18641)
N=26
LIMIT=16000

def invariant_plans(world,modes,initial):
    start=tuple((initial,()) for _ in modes)
    queue=deque([(start,())])
    seen={start}
    plans={}
    truncated=False
    while queue:
        board,plan=queue.popleft()
        if not board[0][1] and all(s==board[0] for s in board):
            plans.setdefault(board[0][0],plan)
        if len(plan)==7:
            continue
        for action in range(IDLE+1):
            nxt=tuple(event(world,mode,s,action) for mode,s in zip(modes,board,strict=True))
            if nxt not in seen:
                if len(seen)>=LIMIT:
                    truncated=True
                    continue
                seen.add(nxt)
                queue.append((nxt,plan+(action,)))
    return plans,truncated

def simulate(w,actual,initial,plan):
    state=(initial,())
    for a in plan:
        state=event(w,actual,state,a)
    return state

def trial(seed,database):
    rng=random.Random(seed)
    side=tuple(rng.choice([j for j in range(4) if j!=a]) for a in range(4))
    guards=tuple(rng.choice([j for j in range(4) if j not in (a,side[a])]) for a in range(4))
    w=World(tuple(rng.randrange(1,3) for _ in range(4)),side,guards)
    original=rng.randrange(16)
    prior=fit_archive(database,w,rng,original)
    shifted=original^(1<<rng.randrange(4))
    for case,truth in [('return',original),('partial',shifted),('inverted',15^original)]:
        actions=[rng.randrange(5) for _ in range(N)]
        states=trace(w,truth,rng.randrange(16),actions)
        errors=losses(w,actions,states)
        consistent=tuple(mode for mode in MODES if errors[mode]==min(errors.values()))
        assert truth in consistent
        estimated={
            'cold':consistent[0],
            'edit':min(MODES,key=lambda m:(errors[m]+.75*(m^prior).bit_count(),m)),
            'ties':min(consistent,key=lambda m:((m^prior).bit_count(),m)),
        }
        scores={m:dict(goals=0,planned=0,solved=0) for m in (*estimated,'unanimous')}
        cut=0
        for start in rng.sample(range(16),4):
            target=[g for g,p in paths(w,truth,start).items() if 4<=len(p)<=7]
            rng.shuffle(target)
            plans={name:paths(w,model,start) for name,model in estimated.items()}
            plans['unanimous'],clipped=invariant_plans(w,consistent,start)
            cut+=clipped
            for arm,choices in plans.items():
                for goal in target[:6]:
                    scores[arm]['goals']+=1
                    if goal in choices:
                        scores[arm]['planned']+=1
                        ok=simulate(w,truth,start,choices[goal])==(goal,())
                        scores[arm]['solved']+=int(ok)
                        if arm=='unanimous':
                            assert ok
        yield dict(seed=seed,scenario=case,ambiguous=len(consistent)>1,
                   truncated_starts=cut,methods=scores)

def run():
    with TemporaryDirectory() as root:
        return [x for seed in SEEDS for x in trial(seed,Path(root)/str(seed))]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

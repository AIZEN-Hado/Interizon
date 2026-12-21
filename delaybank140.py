"""Read a durable episode bank to reconstruct unseen delayed-action regimes."""
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import numpy as np

from jitter import execute, schedule
from lag import changes, features

SEEDS=range(14001,14041)
SCENARIOS=('stable','recurring','partial','unseen')
ARCHIVE=6
PAST_PROBES=96
PREFIX=18
ROLLOUTS=64
PENALTY=2
JITTER=.1
NOISE=.1

def cost(actions,states,owner):
    design=features(actions).reshape(len(actions),3,6)
    observed=changes(states)[:,owner]
    return (design!=observed[:,None,:]).sum(axis=0)

def trace(rng,n,lag,owner):
    actions=rng.integers(0,7,size=n)
    observed=execute(actions,owner,schedule(actions,np.tile(lag,(n,1)),JITTER,rng))[:n+1]
    observed[1:]^=(rng.random(n)<NOISE)*(1<<rng.integers(0,6,n))
    return cost(actions,observed,owner)

def store(path,snapshots,future):
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE bank(epoch INTEGER PRIMARY KEY, fit BLOB NOT NULL)')
        db.executemany('INSERT INTO bank VALUES(?,?)',
                        [(i,row.astype('uint8').tobytes()) for i,row in enumerate(snapshots,1)])
        db.execute('INSERT INTO bank VALUES(?,?)',(100,future.astype('uint8').tobytes()))
    db.close()

def read(path,asof):
    with sqlite3.connect(path) as db:
        rows=db.execute('SELECT fit FROM bank WHERE epoch<=? ORDER BY epoch',(asof,)).fetchall()
    db.close()
    return np.stack([np.frombuffer(b,dtype='uint8').astype(int) for (b,) in rows])

def policies(past,now):
    delays=np.arange(3)[None,:,None]
    disagreement=delays!=past[:,None,:]
    plain=now[np.asarray(past),np.arange(6)].sum(axis=1)
    penalized=now[None,:,:]+PENALTY*disagreement
    choice=penalized.min(axis=1).sum(axis=1).argmin()
    yield 'cold',now.argmin(axis=0)
    yield 'recent',(now+PENALTY*disagreement[-1]).argmin(axis=0)
    yield 'pooled',(now+PENALTY*disagreement.sum(axis=0)/len(past)).argmin(axis=0)
    yield 'episode',past[plain.argmin()]
    yield 'episode_edit',penalized[choice].argmin(axis=0)

def runout(actions,owner,actual_lags,profiles):
    observed=np.stack([execute(act,owner,lag) for act,lag in zip(actions,actual_lags,strict=True)])
    predicted=np.stack([execute(act,owner,profile_for_actions(profiles,act)) for act in actions])
    return dict(endpoint=int((predicted[:,12]==observed[:,12]).sum()),
                settled=int((predicted[:,-1]==observed[:,-1]).sum()))

def profile_for_actions(profile,actions):
    return 1+profile[np.minimum(actions,5)]

def deadlines(owner,lag,profile,jitter):
    hit=settled=0
    for goal in range(1,64):
        selected=[i for i,bit in enumerate(owner) if goal&(1<<bit)]
        actions=np.array(sorted(selected,key=lambda i:-profile[i]))
        actual=1+(lag[actions]-1+jitter[goal,actions])%3
        path=execute(actions,owner,actual)
        hit+=int(path[min(6,len(path)-1)]==goal)
        settled+=int(path[-1]==goal)
    return dict(deadline=hit,goal_settled=settled)

def trial(seed,root,extension=None):
    rng=np.random.default_rng(seed)
    owner=rng.permutation(6)
    prototypes=np.stack([rng.permutation([1,1,2,2,3,3]) for _ in range(3)])
    history=np.stack([trace(rng,PAST_PROBES,prototypes[i%3],owner).argmin(axis=0)
                      for i in range(ARCHIVE)])
    path=root/f'delay-{seed}.sqlite'
    store(path,history,prototypes[0]-1)
    observed=read(path,ARCHIVE)
    assert np.array_equal(history,observed)
    assert len(read(path,100))==ARCHIVE+1
    recurring=prototypes[int(rng.integers(0,2))]
    partial=recurring.copy()
    altered=rng.choice(6,2,replace=False)
    partial[altered]=1+partial[altered]%3
    unseen=rng.integers(1,4,size=6)
    while any(np.count_nonzero(unseen!=p)<3 for p in prototypes):
        unseen=rng.integers(1,4,size=6)
    tests=rng.integers(0,7,size=(ROLLOUTS,12))
    noise=(rng.random((64,6))<JITTER)*rng.integers(1,3,size=(64,6))
    for case,lag in zip(SCENARIOS,(prototypes[-1],recurring,partial,unseen),strict=True):
        now=trace(rng,PREFIX,lag,owner)
        actual_lags=[schedule(t,np.tile(lag,(12,1)),JITTER,rng) for t in tests]
        choices=list(policies(observed,now))
        if extension is not None:
            choices.extend(extension(observed,now))
        for name,profile in [*choices,('true_nominal',lag-1)]:
            row=runout(tests,owner,actual_lags,profile)
            plan=deadlines(owner,lag,profile,noise)
            assert row['settled']==ROLLOUTS and plan['goal_settled']==63
            yield dict(seed=seed,case=case,method=name,
                       exact_lags=int((profile==lag-1).sum()),**row,**plan)

def run():
    with TemporaryDirectory() as directory:
        return [row for seed in SEEDS for row in trial(seed,Path(directory))]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

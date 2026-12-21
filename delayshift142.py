"""Stress delay-profile retrieval with unannounced changes inside the probe window."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from delaybank140 import (ARCHIVE, JITTER, NOISE, PAST_PROBES, PREFIX, ROLLOUTS,
                          deadlines, policies, read, runout, store, trace)
from delaygate141 import gate
from jitter import execute, schedule
from lag import changes, features

SEEDS=range(14201,14241)
CUTS=(6,9,12)
SWITCH_COST=8

def observe(rng,owner,before,after,change):
    obs_actions=rng.integers(0,7,size=PREFIX)
    lags=np.tile(before,(PREFIX,1))
    lags[change:]=after
    actual=execute(obs_actions,owner,schedule(obs_actions,lags,JITTER,rng))[:PREFIX+1]
    actual[1:]^=(rng.random(PREFIX)<NOISE)*(1<<rng.integers(0,6,PREFIX))
    return obs_actions,changes(actual)[:,owner]

def split_view(mismatch):
    aggregate=mismatch.sum(axis=0)
    original=aggregate.min(axis=0).sum()
    chosen=aggregate
    cutoff=0
    for cut in CUTS:
        left=mismatch[:cut].sum(axis=0)
        right=mismatch[cut:].sum(axis=0)
        error=left.min(axis=0).sum()+right.min(axis=0).sum()+SWITCH_COST
        if error<original:
            original,chosen,cutoff=error,right,cut
    return chosen,cutoff

def compare(banks,mismatch):
    chosen,cut=split_view(mismatch)
    for label,current,n in [('full',mismatch.sum(axis=0),0),
                            ('suffix',mismatch[9:].sum(axis=0),9),
                            ('split',chosen,cut)]:
        ref=dict(policies(banks,current))
        if label!='split':
            yield 'cold_'+label,ref['cold'],n
            yield 'pooled_'+label,ref['pooled'],n
        yield 'gate_'+label,dict(gate(banks,current))['gated'],n

def trial(seed,root,extension=None):
    rng=np.random.default_rng(seed)
    owner=rng.permutation(6)
    profiles=np.stack([rng.permutation([1,1,2,2,3,3]) for _ in range(3)])
    historic=[trace(rng,PAST_PROBES,profiles[i%3],owner).argmin(axis=0) for i in range(ARCHIVE)]
    path=root/f'shift-{seed}.sqlite'
    store(path,historic,profiles[0]-1)
    bank=read(path,ARCHIVE)
    assert np.array_equal(bank,historic)
    start=profiles[0]
    partial=start.copy()
    altered=rng.choice(6,2,replace=False)
    partial[altered]=1+partial[altered]%3
    unseen=rng.integers(1,4,size=6)
    while any(np.count_nonzero(unseen!=p)<3 for p in profiles):
        unseen=rng.integers(1,4,size=6)
    tests=rng.integers(0,7,size=(ROLLOUTS,12))
    jitter=(rng.random((64,6))<JITTER)*rng.integers(1,3,size=(64,6))
    change=int(rng.integers(7,12))
    for label,tail in [('stable',start),('switch_partial',partial),('switch_novel',unseen)]:
        actions,observed=observe(rng,owner,start,tail,change)
        mismatch=features(actions).reshape(PREFIX,3,6)!=observed[:,None,:]
        actual=[schedule(t,np.tile(tail,(12,1)),JITTER,rng) for t in tests]
        choices=list(compare(bank,mismatch))
        if extension is not None:
            choices.extend(extension(bank,actions,observed,mismatch))
        for method,fit,detected in choices:
            rolled=runout(tests,owner,actual,fit)
            results=deadlines(owner,tail,fit,jitter)
            assert rolled['settled']==ROLLOUTS and results['goal_settled']==63
            yield dict(seed=seed,case=label,method=method,cut=detected,
                       true_cut=0 if label=='stable' else change,
                       endpoint=rolled['endpoint'],deadline=results['deadline'])

def run():
    with TemporaryDirectory() as root:
        return [r for seed in SEEDS for r in trial(seed,Path(root))]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

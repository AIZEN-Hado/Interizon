"""Onset search with explicit remainders from pre-change issued actions."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from delaygate141 import gate
from delayshift142 import trial
from lag import features

SEEDS=range(14301,14341)
ONSET=range(6,13)
FIXED_COST=2
EDIT_COST=1

def response(actions):
    return features(actions).reshape(len(actions),3,6)

def alternatives(bank,actions,observed,mismatch):
    baseline=dict(gate(bank,mismatch.sum(axis=0)))['gated']
    # Compare to flexible full-window fitting, then emit the frozen gate
    # if the harder null cannot be rejected.
    null=int(mismatch.sum(axis=0).min(axis=0).sum())
    bits=np.arange(observed.shape[1])
    t=np.arange(len(actions))
    choices=[(null,0,baseline)]
    for cut in ONSET:
        left=response(np.where(t<cut,actions,6))
        right=response(np.where(t>=cut,actions,6))
        for old in np.unique(bank,axis=0):
            carry=left[:,old,bits]
            actual=observed^carry
            raw=(right!=actual[:,None,:]).sum(axis=0)
            costs=raw+EDIT_COST*(np.arange(3)[:,None]!=old)
            current=costs.argmin(axis=0)
            score=int(costs[current,bits].sum())+FIXED_COST
            choices.append((score,cut,current))
    _,cut,fit=min(choices,key=lambda choice:choice[:2])
    yield 'issue_split',fit,cut

def run():
    with TemporaryDirectory() as directory:
        path=Path(directory)
        return [r for seed in SEEDS for r in trial(seed,path,alternatives)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

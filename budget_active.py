"""Paired stress tests on seeds disjoint from the pilot."""
from active import run
import json
import numpy as np

def sweep():
    for budget in [4,6,8,10,12]:
        for seed in range(4301,4321):
            for policy in ("gain","target","reserve"):
                yield run(seed,"stable",policy,budget)

def summary(rows,control="target"):
    for b in [4,6,8,10,12]:
        x=np.array([[r["correct"]/r["total"] for r in rows
                    if r['policy']==p and r['budget']==b] for p in ("gain",control)])
        delta=x[0]-x[1]
        ci=np.quantile(np.random.default_rng(71).choice(delta,(10000,len(delta))).mean(axis=1),[.025,.975])
        print(b,np.round(100*np.r_[x.mean(axis=1),delta.mean(),ci],3))

if __name__=="__main__":
    for row in sweep(): print(json.dumps(row),flush=True)

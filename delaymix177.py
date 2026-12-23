"""Risk-conditioned delayed memory planning under different action deadlines."""
import json
import numpy as np
from scipy.optimize import linear_sum_assignment

from delaybank140 import ARCHIVE,JITTER,PAST_PROBES,trace
from delayrisk176 import NOMINAL,cdfs,permute,posterior

SEEDS=range(17701,17733)
PROBES=(18,36)

def policies(ids,latest,weight,distribution):
    ids=np.asarray(ids)
    major=(weight[:,None,None]*distribution).sum(axis=0)
    avg=NOMINAL@major
    cdf=cdfs(distribution,JITTER)
    marginal=(weight[:,None,None]*cdf).sum(axis=0)
    slot=np.arange(len(ids))
    limits=(latest[ids][None,:]-slot[:,None]).clip(0,3)
    assignments=marginal[limits,ids[None,:]]
    positions,chosen=linear_sum_assignment(-np.log(np.maximum(1e-15,assignments)))
    permutations=permute(tuple(ids))
    per_limits=(latest[permutations]-slot[None,:]).clip(0,3)
    joint=weight@cdf[:,per_limits,permutations].prod(axis=2)
    return {
        'edf':ids[np.argsort(latest[ids],kind='stable')],
        'mean_slack':ids[np.argsort((latest-avg)[ids],kind='stable')],
        'mode_slack':ids[np.argsort((latest-major.argmax(axis=0))[ids],kind='stable')],
        'marginal':ids[chosen[np.argsort(positions)]],
        'joint':permutations[int(joint.argmax())],
    }

def world(seed):
    rng=np.random.default_rng(seed)
    owner=rng.permutation(6)
    prototypes=np.stack([rng.permutation([1,1,2,2,3,3]) for _ in range(3)])
    bank=np.stack([trace(rng,PAST_PROBES,prototypes[i%3],owner).argmin(axis=0)
                   for i in range(ARCHIVE)])
    new=rng.integers(1,4,6)
    while any(np.count_nonzero(new!=x)<3 for x in prototypes):
        new=rng.integers(1,4,6)
    # Precommitted simulator randomness shared by every scheduler.
    for mode,true in [('recurrent',prototypes[0]),('novel',new)]:
        deadline=rng.integers(3,8,(64,6))
        timer=(rng.random((64,6))<JITTER)*rng.integers(1,3,(64,6))
        for probes in PROBES:
            learned=posterior(bank,trace(rng,probes,true,owner))
            counts={}
            distinct=0
            for goal in range(1,64):
                ids=tuple(i for i,b in enumerate(owner) if goal&(1<<b))
                options=policies(ids,deadline[goal],*learned)
                distinct+=int(not np.array_equal(options['joint'],options['marginal']))
                for method,issued in options.items():
                    observed=1+(true[issued]-1+timer[goal,issued])%3+np.arange(len(issued))
                    counts[method]=counts.get(method,0)+int(np.all(observed<=deadline[goal,issued]))
            yield dict(seed=seed,scenario=mode,probes=probes,selection_difference=distinct,successes=counts)

def run():
    return [r for seed in SEEDS for r in world(seed)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

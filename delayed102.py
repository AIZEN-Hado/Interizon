"""Source-specific policy under delayed audit labels and planned shift."""
import json
from itertools import product
import numpy as np
from calibrate101 import box, interval
from frontier100 import analyze, design, PRIORS, terminal

SEEDS=(10213,10231,10241,10253)
BASE=(.95,.05)
DELAY=2
AUDIT=200
ABRUPT=[BASE]*5+[(.68,.32)]*6+[BASE]*5
GRADUAL=[(.95-.024*min(i,15-i),.05+.024*min(i,15-i)) for i in range(16)]


def padded_box(counts,total,widen):
    bounds=[interval(k,total) for k in counts]
    return tuple(product(*((max(0,l-widen),min(1,u+widen)) for l,u in bounds)))


def replay(rates,seed):
    rng=np.random.default_rng(seed)
    static_labels=rng.binomial(1200,BASE)
    static=design(box(static_labels,1200))
    baseline=[(p,terminal(p,.955),1.) for p in PRIORS]
    pending=[]
    score=[]
    for t,actual in enumerate(rates):
        pending.append(rng.binomial(AUDIT,actual))
        cutoff=t-DELAY
        window=pending[max(0,cutoff-2):cutoff+1] if cutoff>=0 else []
        if window:
            counts=np.sum(window,axis=0)
            total=AUDIT*len(window)
            oldest=max(0,cutoff-2)
        else:
            counts,total,oldest=static_labels,1200,0
        rolling=design(box(counts,total))
        padded=design(padded_box(counts,total,.025*(t-oldest)))
        score.append({name:analyze(policy,actual) for name,policy in
                 [('baseline',baseline),('static',static),('rolling',rolling),('padded',padded)]})
    return score


def run():
    out={}
    for name,rates in [('abrupt',ABRUPT),('gradual',GRADUAL)]:
        paths=[replay(rates,seed) for seed in SEEDS]
        summary={}
        for method in paths[0][0]:
            rows=[r[method] for path in paths for r in path]
            summary[method]={field:round(float(np.mean([r[field] for r in rows])),8)
                             for field in ('cost','fpr','recall','reads')}
            summary[method]['violations']=sum(bool(
                r['fpr']>paths[0][0]['baseline']['fpr']+1e-7) for r in rows)
            summary[method]['max_fpr']=max(r['fpr'] for r in rows)
        out[name]={'summary':summary,'paths':paths}
    return out

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

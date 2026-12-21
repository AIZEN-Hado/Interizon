"""Batch signal-rate monitor with an explicit blind-spot counterexample."""
import json
import numpy as np
from scipy.stats import binom
from delayed102 import replay, ABRUPT, GRADUAL, BASE, SEEDS
from calibrate101 import box
from frontier100 import analyze, design
from robust98 import PRIORS

WIDGET=(.08,.95)
SIZE=400
OVERHEAD=.4*2*SIZE/24000


def has_alarm(rates,reference,rng):
    for p in WIDGET:
        predicted=[p*s+(1-p)*f for s,f in reference]
        limits=(binom.ppf(.005,SIZE,min(predicted)),binom.ppf(.995,SIZE,max(predicted)))
        s,f=rates
        seen=rng.binomial(SIZE,p*s+(1-p)*f)
        if not limits[0]<=seen<=limits[1]:
            return True
    return False


def run():
    out={}
    for name,rates in [('abrupt',ABRUPT),('gradual',GRADUAL),('stable',[BASE]*16)]:
        rows=[]
        for i,seed in enumerate(SEEDS):
            calibration=np.random.default_rng(seed).binomial(1200,BASE)
            ref=box(calibration,1200)
            path=replay(rates,seed)
            for extra in (10317,10343):
                rng=np.random.default_rng(extra+i)
                for t,actual in enumerate(rates):
                    alarm=has_alarm(actual,ref,rng)
                    r=path[t]['baseline' if alarm else 'padded']
                    rows.append((alarm,r))
        out[name]=dict(alarms=sum(a for a,r in rows),n=len(rows),
                       wrong_periods=sum(bool(r['fpr']>.00359722) for a,r in rows),
                       cost=round(float(np.mean([r['cost'] for a,r in rows]))+OVERHEAD,8),
                       recall=round(float(np.mean([r['recall'] for a,r in rows])),8))
    # Stable score extremes, but evidence for actionable interior scores degrades.
    from frontier100 import moment
    ref=box(np.array([1140,60]),1200)
    policy=design(ref)
    vector=sum(w*moment(tree,p,*(BASE if p in WIDGET else (.60,.35)))
               for p,tree,w in policy)/len(PRIORS)
    rng=np.random.default_rng(10388)
    out['hidden']={'alarms':sum(has_alarm(BASE,ref,rng) for _ in range(128)),
                   'cost':round(float(vector[0])+OVERHEAD,8),
                   'fpr':round(float(vector[1]/(1-np.mean(PRIORS))),8)}
    return out

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

"""Construct observationally matched drift and compare labelled audits."""
import json
import numpy as np
from scipy.stats import binom
from calibrate101 import box
from frontier100 import PRIORS,design,moment,terminal
from delayed102 import BASE


def shifted(p):
    delta=min(.30,.8*p/(1-p))
    return BASE[0]-delta*(1-p)/p,BASE[1]+delta


def outcome(policy,fn):
    return sum(w*moment(tree,p,*fn(p)) for p,tree,w in policy)/len(PRIORS)


def emits(policy,p):
    return sum(w*int(isinstance(tree,tuple) and tree[1]=='commit')
               for prior,tree,w in policy if prior==p)


def run():
    policy=design(box(np.array([1140,60]),1200))
    limit=[(p,terminal(p,.955),1.) for p in PRIORS]
    keys=sorted(PRIORS,key=lambda p:emits(policy,p)*(1-p),reverse=True)[:2]
    rng=np.random.default_rng(10423)
    assert all(abs(sum([p*shifted(p)[0],(1-p)*shifted(p)[1]])-
                   (p*BASE[0]+(1-p)*BASE[1]))<1e-12 for p in PRIORS)
    original=outcome(policy,lambda p:BASE)
    bad=outcome(policy,shifted)
    baseline=outcome(limit,lambda p:BASE)
    scores={}
    observed=np.array([p*BASE[0]+(1-p)*BASE[1] for p in PRIORS])
    samples=rng.binomial(100,observed,size=(256,len(PRIORS)))
    lower=binom.ppf(.002,100,observed)
    upper=binom.ppf(.998,100,observed)
    shared=((samples<lower)|(samples>upper)).any(axis=1)
    for name,fn,results in [('stable',lambda p:BASE,original),('hidden',shifted,bad)]:
        flagged=[]
        for _ in range(256):
            hits=rng.binomial(100,[fn(p)[0] for p in keys])
            wrong=rng.binomial(100,[fn(p)[1] for p in keys])
            flagged.append(bool((hits<binom.ppf(.0125,100,BASE[0])).any() or
                                (wrong>binom.ppf(.9875,100,BASE[1])).any()))
        rate=np.mean(flagged)
        audit_count=400
        audit_read_cost=.4*audit_count/24000
        costs=rate*baseline[0]+(1-rate)*results[0]+audit_read_cost
        scores[name]=dict(unlabelled_alarms=int(sum(shared)),labelled_alarms=sum(flagged),
                          no_guard_cost=round(float(results[0]),8),audited_cost=round(float(costs),8),
                          no_guard_fpr=round(float(results[1]/(1-np.mean(PRIORS))),8),
                          audited_fpr=round(float((rate*baseline[1]+(1-rate)*results[1])/
                                                  (1-np.mean(PRIORS))),8),
                          break_even_label_cost=round(float((baseline[0]-costs)*24000/audit_count),8))
    return dict(audited_priors=keys,baseline_cost=round(float(baseline[0]),8),metrics=scores)

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

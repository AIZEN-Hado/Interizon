"""Independent, labelled calibration of source-specific evidence."""
import json
from itertools import product
import numpy as np
from scipy.stats import beta
from frontier100 import analyze,design,moment,PRIORS,terminal
from robust98 import population

SOURCES=((.95,.05),(.84,.13),(.65,.30),(.56,.39))
SHIFT=((.70,.25),(.70,.25),(.65,.30),(.56,.39))
AUDIT=1200


def interval(good,n):
    alpha=.05/4
    return (float(beta.ppf(alpha,good,n-good+1)) if good else 0.,
            float(beta.ppf(1-alpha,good+1,n-good)) if good<n else 1.)


def box(counts,n):
    return tuple(product(*(interval(k,n) for k in counts)))


def empirical(data,policy,seed):
    rng=np.random.default_rng(seed)
    choices={}
    for p,node,w in policy:
        choices.setdefault(p,[]).append((node,w))
    out=dict(n=0,false=0,true=0,wrong=0,writes=0,cost=0.,reads=0)
    for (p,truth,signal),n in data.items():
        nodes,weights=zip(*choices[p])
        selected=rng.multinomial(n,np.array(weights)/sum(weights))
        for tree,k in zip(nodes,selected):
            if not k:
                continue
            read=int(isinstance(tree,tuple))
            action=tree[signal] if read else tree
            out['n']+=int(k)
            out['true' if truth else 'false']+=int(k)
            out['wrong']+=int(k)*(action=='commit' and not truth)
            out['writes']+=int(k)*(action=='commit' and truth)
            out['reads']+=int(k)*read
            out['cost']+=int(k)*(.4*read+{'keep':5*truth,'defer':1,'commit':12*(not truth)}[action])
    out['cost']=round(out['cost']/out['n'],6)
    return out


def run():
    rng=np.random.default_rng(10100)
    audits=rng.binomial(AUDIT,np.array(SOURCES))
    pooled=design(box(audits.sum(axis=0),AUDIT*len(SOURCES)))
    baseline=[(p,terminal(p,.955),1.) for p in PRIORS]
    rows={}
    for i,count in enumerate(audits):
        calibrated=design(box(count,AUDIT))
        entry={'calibration':count.tolist(),'stable':{},'shift':{}}
        for panel,rate in [('stable',SOURCES[i]),('shift',SHIFT[i])]:
            data=population(10150+i,rate,48000)
            for key,policy in [('baseline',baseline),('pooled',pooled),
                               ('calibrated',calibrated),('oracle',design((rate,)))]:
                entry[panel][key]={'exact':analyze(policy,rate),
                                    'sample':empirical(data,policy,10190+i)}
        rows[str(i)]=entry
    return rows

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

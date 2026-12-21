"""Exact policy frontier for a finite Bernoulli evidence model."""
import json
from itertools import product
import numpy as np
from scipy.optimize import linprog
from robust98 import PRIORS, COST, terminal

REGIMES=((.95,.05),(.80,.15),(.65,.30),(.58,.39))
HELD=((.92,.09),(.82,.18),(.70,.25),(.61,.36))
ACTIONS=("keep","defer","commit")


def possibilities(reads):
    """A policy tree maps up to two sequential observations to actions."""
    result=[a for a in ACTIONS]
    for _ in range(reads):
        result=list(ACTIONS)+list(product(result,repeat=2))
    return result


def moment(tree,p,tpr,fpr,read_cost=COST.read,correlation=0,previous=None):
    """Vector of (expected loss, wrong writes, correct writes, reads)."""
    if isinstance(tree,str):
        return np.array([{"keep":p*COST.missed_update,"defer":COST.defer,
                          "commit":(1-p)*COST.wrong_write}[tree],
                         (1-p)*(tree=="commit"), p*(tree=="commit"),0.])
    # The next signal copies the previous observation with given probability.
    if previous is not None:
        tpr1=(1-correlation)*tpr+correlation*previous
        fpr1=(1-correlation)*fpr+correlation*previous
    else:
        tpr1,fpr1=tpr,fpr
    totals=np.array([read_cost,0.,0.,1.])
    for obs,subtree in enumerate(tree):
        a,b=(tpr1,fpr1) if obs else (1-tpr1,1-fpr1)
        mass=p*a+(1-p)*b
        if mass:
            totals+=mass*moment(subtree,p*a/mass,tpr,fpr,read_cost,correlation,obs)
    return totals


def design(regimes,reads=1,read_cost=COST.read):
    nodes=possibilities(reads)
    n=len(nodes)
    cases=np.array([[moment(tree,p,*r,read_cost) for p in PRIORS for tree in nodes]
                    for r in regimes])
    budget=sum(1-p for p in PRIORS if terminal(p,.955)=="commit")
    eq=np.kron(np.eye(len(PRIORS)),np.ones((1,n)))
    opt=linprog(cases[:,:,0].mean(axis=0),A_ub=cases[:,:,1],
                b_ub=np.full(len(regimes),budget),A_eq=eq,b_eq=np.ones(len(PRIORS)),
                bounds=(0,1),method="highs")
    if not opt.success:
        raise RuntimeError(opt.message)
    return [(p,tree,float(w)) for (p,tree),w in zip(product(PRIORS,nodes),opt.x) if w>1e-10]


def analyze(policy,rate,correlation=0):
    out=sum(w*moment(tree,p,*rate,correlation=correlation) for p,tree,w in policy)/len(PRIORS)
    o=out.tolist()
    return dict(cost=round(o[0],8), fpr=round(o[1]/(1-np.mean(PRIORS)),8),
                recall=round(o[2]/np.mean(PRIORS),8),reads=round(o[3],8))


def run():
    base=[(p,terminal(p,.955),1.) for p in PRIORS]
    policies={'baseline':base,'robust':design(REGIMES),
              'nominal':design(REGIMES[:1]),'robust_free':design(REGIMES,read_cost=0)}
    return {str(r):{name:analyze(p,r) for name,p in
                    {**policies,'oracle':design((r,))}.items()} for r in HELD}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

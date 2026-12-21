"""Matched false-write rates for one optional evidence read."""
import itertools
import json
import random
from collections import Counter

from decision import Loss, posterior

PRIORS=(.03,.08,.16,.28,.4,.5,.6,.72,.84,.9,.95,.98)
GRID=tuple(i/200 for i in range(160,201))
CAL_RATES=((.95,.05),(.80,.15),(.65,.30))
TEST_RATES=((.93,.07),(.79,.17),(.68,.27),(.58,.39))
ASSUMED=CAL_RATES[0]
BUDGET=.01
COST=Loss()


def terminal(p, threshold):
    if p>=threshold:
        return "commit"
    return "keep" if p*COST.missed_update<COST.defer else "defer"


def direct_risk(p, action):
    return {"commit":(1-p)*COST.wrong_write,"keep":p*COST.missed_update,
            "defer":COST.defer}[action]


def plan(p, threshold, mode, regimes=CAL_RATES):
    direct=terminal(p,threshold)
    if mode=="no_read":
        return False,(direct,direct)
    rates=regimes if mode=="robust" else (ASSUMED,)
    post={y:tuple(posterior(p,s if y else 1-s,f if y else 1-f) for s,f in rates)
          for y in (False,True)}
    actions=[]
    for y in (False,True):
        lower=min(q for q,_ in post[y])
        upper=max(q for q,_ in post[y])
        if lower>=threshold:
            actions.append("commit")
        elif upper*COST.missed_update<COST.defer:
            actions.append("keep")
        else:
            actions.append("defer")
    if mode=="always":
        return True,tuple(actions)
    costs=[COST.read+sum(post[y][i][1]*direct_risk(post[y][i][0],actions[y])
                        for y in (False,True)) for i in range(len(rates))]
    return (True,tuple(actions)) if max(costs)<direct_risk(p,direct) else (False,(direct,direct))


def population(seed, rates, n=24000):
    rng=random.Random(seed)
    data=Counter()
    s,f=rates
    for _ in range(n):
        p=rng.choice(PRIORS)
        y=rng.random()<p
        signal=rng.random()<(s if y else f)
        data[p,y,signal]+=1
    return data


def measure(data, mode, threshold, regimes=CAL_RATES):
    lookup={p:plan(p,threshold,mode,regimes) for p in PRIORS}
    out=Counter(n=sum(data.values()),true=0,false=0,writes=0,wrong=0,reads=0,missed=0,deferred=0)
    for (p,y,signal),n in data.items():
        read,actions=lookup[p]
        action=actions[signal]
        out['true' if y else 'false']+=n
        out['reads']+=n*read
        if action=='commit':
            out['writes' if y else 'wrong']+=n
        elif action=='keep' and y:
            out['missed']+=n
        elif action=='defer':
            out['deferred']+=n
    out['fpr']=round(out['wrong']/out['false'],6)
    out['recall']=round(out['writes']/out['true'],6)
    out['cost']=round((COST.wrong_write*out['wrong']+COST.missed_update*out['missed']
                      +COST.read*out['reads']+COST.defer*out['deferred'])/out['n'],6)
    return out


def run():
    calibration=[population(9800+i,r) for i,r in enumerate(CAL_RATES)]
    tests={str(r):population(9850+i,r) for i,r in enumerate(TEST_RATES)}
    result={}
    for mode in ("no_read","always","nominal","robust"):
        viable=[]
        for threshold in GRID:
            values=[measure(data,mode,threshold) for data in calibration]
            if max(v['fpr'] for v in values)<=BUDGET:
                viable.append((sum(v['cost'] for v in values),threshold,values))
        _,best,cal=min(viable,key=lambda v:(v[0],v[1]))
        result[mode]={'threshold':best,'dev':cal,
                      'test':{r:measure(data,mode,best) for r,data in tests.items()}}
    return result


if __name__=="__main__":
    print(json.dumps(run(),indent=2))

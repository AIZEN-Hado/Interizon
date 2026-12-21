"""Two thresholds allow replacing unsafe direct writes with evidence-backed ones."""
import json
from itertools import product
from robust98 import population, measure, terminal, direct_risk, posterior, COST, PRIORS

DEV=((.95,.05),(.80,.15),(.65,.30),(.58,.39))
TEST=((.92,.09),(.82,.18),(.70,.25),(.61,.36))
CUTS=(.90,.93,.95,.955,.97,.98,.985,.99,.995,1.)


def two_plan(p,direct_cut,retrieved_cut,rates=DEV):
    direct=terminal(p,direct_cut)
    opinions=[tuple(posterior(p,s if val else 1-s,f if val else 1-f) for s,f in rates)
              for val in (False,True)]
    actions=[]
    for row in opinions:
        q_min=min(q for q,_ in row)
        q_max=max(q for q,_ in row)
        actions.append("commit" if q_min>=retrieved_cut else
                       "keep" if q_max*COST.missed_update<COST.defer else "defer")
    worst=max(COST.read+sum(row[i][1]*direct_risk(row[i][0],a)
                            for row,a in zip(opinions,actions)) for i in range(len(rates)))
    return (True,tuple(actions)) if worst<direct_risk(p,direct) else (False,(direct,direct))


def compare(data, policy):
    out=dict(reads=0,wrong=0,writes=0,true=0,false=0)
    value=0
    for (p,y,obs),count in data.items():
        read,actions=policy[p]
        a=actions[obs]
        out['reads']+=read*count
        out['wrong']+=(a=='commit' and not y)*count
        out['writes']+=(a=='commit' and y)*count
        out['true' if y else 'false']+=count
        value+=count*(COST.read*read+{'commit':COST.wrong_write*(not y),
            'keep':COST.missed_update*y,'defer':COST.defer}[a])
    out['cost']=round(value/sum(data.values()),6)
    out['recall']=round(out['writes']/out['true'],6)
    return out


def run():
    baselines={p:(False,(terminal(p,.955),)*2) for p in PRIORS}
    development=[population(9900+i,r) for i,r in enumerate(DEV)]
    limits=[compare(data,baselines)['wrong'] for data in development]
    options=[]
    for direct,after in product(CUTS,repeat=2):
        policy={p:two_plan(p,direct,after) for p in PRIORS}
        stats=[compare(data,policy) for data in development]
        if all(row['wrong']<=limit for row,limit in zip(stats,limits)):
            options.append((sum(row['cost'] for row in stats),direct,after,policy))
    _,direct,after,best=min(options,key=lambda x:x[:3])
    evaluation={}
    for i,rates in enumerate(TEST):
        group=[]
        for j in range(8):
            data=population(9950+8*i+j,rates)
            a=compare(data,best)
            b=compare(data,baselines)
            group.append((a,b))
        evaluation[str(rates)]=group
    return {'cutoffs':[direct,after],'limits':limits,'test':evaluation,
            'policy':best}


if __name__=='__main__':
    print(json.dumps(run(),indent=2))

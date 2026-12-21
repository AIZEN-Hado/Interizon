"""Paired differences across seeds, with the same action mask per episode."""
import json
import numpy as np

def compare(path):
    with open(path) as f: rows=list(map(json.loads,f))
    for case in ('normal','near','noisy'):
        data=[r for r in rows if r['case']==case]
        seeds=sorted({r['seed'] for r in data})
        values=[]
        for seed in seeds:
            def rate(policy):
                part=[r for r in data if r['policy']==policy and r['seed']==seed]
                assert sorted(r['k'] for r in part)==[6,18,36]
                return sum(r['mixture'] for r in part)/sum(r['held'] for r in part)
            values.append(rate('gain')-rate('balanced'))
        boot=np.random.default_rng(700).choice(values,(10000,len(values))).mean(axis=1)
        print(case,100*np.r_[np.mean(values),np.quantile(boot,[.025,.975])])
        for k in (6,18,36):
            a=[r for r in data if r['policy']=='gain' and r['k']==k]
            print('actual',k,'learned mean',np.mean([r['discovered'] for r in a]),
                  'ARI',np.mean([r['ari'] for r in a]))
if __name__=='__main__': compare('matched.jsonl')

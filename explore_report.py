import json
import numpy as np

def summarize(rows):
    for case in ('stable','drift','noise'):
        for b in (4,10):
            sub=[r for r in rows if r['case']==case and r['budget']==b]
            data={}
            for r in sub:
                key=r['policy']+('+' if r['revise'] else '')
                data.setdefault(key,{})[r['seed']]=r
            if not data: continue
            print(case,b,'policy  accuracy%  ARI  edits  breadth  bits  late%')
            for k,d in data.items():
                a=np.mean([[100*r['correct']/r['total'],r['ari'],r['edits'],r['breadth'],
                            r['bits'],200*r['late']/r['total']] for r in d.values()],axis=0)
                print(k,np.round(a,3))
            for l,r in [('full','balanced'),('full','gain'),('full','no_error'),('full+','full'),('balanced+','balanced'),('value','balanced')]:
                if l not in data or r not in data: continue
                seeds=sorted(data[l].keys() & data[r].keys())
                delta=np.array([100*(data[l][s]['correct']-data[r][s]['correct'])/data[l][s]['total'] for s in seeds])
                boot=np.random.default_rng(73).choice(delta,(10000,len(delta))).mean(1)
                print(l,r,np.round(np.r_[delta.mean(),np.quantile(boot,[.025,.975])],2))

if __name__=='__main__':
    for path in ['exploration.jsonl','forecast.jsonl']:
        with open(path) as f: summarize(list(map(json.loads,f)))

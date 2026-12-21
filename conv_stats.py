"""Paired cluster bootstrap. Inputs are rank logs, no dialogue text."""
import json, sys
from pathlib import Path
import numpy as np
from conversation import report

def complete(r,m):
    return sum(j<=5 for j in r['hits'][m])==r['size']

def analyze(path):
    report(path)
    groups=[json.loads(line)['rows'] for line in Path(path).read_text().splitlines()]
    draw=np.random.default_rng(20261221).integers(len(groups),size=(20000,len(groups)))
    for label,condition in [('all',lambda r: True),('multi',lambda r:r['sessions']>1),
                            ('multi feasible',lambda r:r['sessions']>1 and r['size']<=5),
                            ('single session',lambda r:r['sessions']==1)]:
        subset=[[r for r in g if condition(r)] for g in groups]
        rows=sum(subset,[])
        n=np.array(list(map(len,subset)))
        print(label,len(rows),'complete',sum(complete(r,'context') for r in rows),
              'any',sum(any(j<=5 for j in r['hits']['context']) for r in rows))
        for base in ('word','blend','speaker'):
            d=np.array([sum(complete(r,'context')-complete(r,base) for r in g) for g in subset])
            delta=100*d[draw].sum(1)/n[draw].sum(1)
            print(base,d.tolist(),round(100*d.sum()/n.sum(),2),np.percentile(delta,[2.5,97.5]).round(2))
if __name__=='__main__':
    analyze(sys.argv[1])

"""Do signed observations need the custom weighting? Disjoint simulation seeds."""
import numpy as np
import json
from effect_bench import draw,VIEWS
from effects import score

def compare(seed,scenario):
    x,ref,test=draw(seed,12,scenario)
    n=len(ref)
    truth=np.array([ref.index(y) for y in test])
    s=score(x,n,VIEWS['signed'])
    l1=np.zeros_like(s)
    naive=np.zeros_like(s)
    for view in VIEWS['signed']:
        f=x[view]
        norm=f/np.maximum(1,f.sum(axis=1,keepdims=True))
        l1+=np.minimum(norm[n:,None,:],norm[None,:n,:]).sum(axis=2)
        # Each observation is a categorical draw conditional on the reference class.
        p=f[:n]+.5
        naive+=f[n:]@np.log(p/p.sum(axis=1,keepdims=True)).T
    return [int((v.argmax(axis=1)==truth).sum()) for v in (s,l1,naive)]

if __name__=='__main__':
    for scenario in ('standard','sparse','inverted'):
        rows=np.array([compare(i,scenario) for i in range(1201,1231)])
        print(json.dumps(dict(condition=scenario,total=len(rows)*36,
            **dict(zip(['profile','intersection','naive_bayes'],rows.sum(axis=0).tolist())))))

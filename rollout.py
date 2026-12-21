"""Compare horizon-6 and one-step selection with identical model fits."""
import json
from collections import defaultdict
import numpy as np
from sequence import score,controls

def loss(model,validation,horizon):
    errors=0
    for i in range(0,len(validation),horizon):
        state=validation[i][0]
        for _,prev,a,target in validation[i:i+horizon]:
            state=None if state is None else model(state,prev,a)
            errors+=int(state!=target)
    return errors

class Fit:
    def __init__(self,mode,cache):
        self.mode,self.cache=mode,cache
    def learn(self,trace):
        if not self.cache:
            for name,m in controls()[1:]:
                errors=[0]*4
                for i in range(0,160,40):
                    m.learn(trace[:i]+trace[i+40:])
                    vals=[loss(m,trace[i:i+40],h) for h in (1,6)]
                    if i==120: errors[:2]=vals
                    for j in range(2): errors[j+2]+=vals[j]
                m.learn(trace)
                self.cache[name]=(m,errors)
        if self.mode in self.cache: self.family=self.mode
        else:
            idx=['single','trajectory','blocked','block_trajectory'].index(self.mode)
            self.family=min(self.cache,key=lambda k:self.cache[k][1][idx])
        self.model=self.cache[self.family][0]
    def __call__(self,*args): return self.model(*args)

def run():
    for kind in ('triple','majority'):
        for seed in range(3101,3141):
            cache={}
            models=[(s,Fit(s,cache)) for s in ('mask3','tree3','single','trajectory','blocked','block_trajectory')]
            for row,(_,m) in zip(score(seed,kind,160,models),models,strict=True):
                print(json.dumps(dict(row,family=m.family)),flush=True)

def compare(data,pairs):
    for kind in sorted({r['kind'] for r in data}):
        rows=defaultdict(dict)
        for r in data:
            if r['kind']==kind: rows[r['method']][r['seed']]=r['solved']
        print(kind,{k:sum(d.values()) for k,d in rows.items()})
        for a,b in pairs:
            assert rows[a].keys()==rows[b].keys()
            diff=np.array([y-rows[b][s] for s,y in rows[a].items()])*100/64
            boot=np.random.default_rng(51).choice(diff,(10000,len(diff))).mean(1)
            print(a,b,np.round([diff.mean(),*np.quantile(boot,[.025,.975])],2))
if __name__=='__main__': run()

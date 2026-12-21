"""Matched fresh-outcome benchmark. No withheld-action constraint."""
import json
import numpy as np
from sklearn.metrics import adjusted_rand_score
from explore import Explorer
from world import predictive

def trial(seed,case,budget,policy,revise=False):
    rng=np.random.default_rng(seed)
    A,Y,K=8,4,12
    tables=rng.integers(Y,size=(K,A))
    shifted=tables.copy()
    for i in range(K//2):
        subset=rng.choice(A,4,replace=False)
        shifted[i,subset]=(shifted[i,subset]+1)%Y
    order=np.concatenate([rng.permutation(K) for _ in range(8)])
    model=Explorer((A,Y),policy,seed+9200)
    correct=distinct=local=0
    loss=0.
    true=[]
    trajectory=[]
    for t,i in enumerate(order):
        drift=case=='drift' and t>=len(order)//2
        latent=(shifted if drift else tables)[i]
        true.append(int(i+K if drift and i<K//2 else i))
        noise=np.full(A,.08)
        if case=='noise': noise[:2]=.75
        # Same potential probes and same independent future draw across policies and budgets.
        y=(latent[:,None]+(rng.random((A,13))<noise[:,None])*rng.integers(1,Y,(A,13)))%Y
        x=np.zeros((A,Y),int)
        for _ in range(budget):
            a,p=model.select(x)
            result=y[a,x[a].sum()]
            model.feedback(a,result,p)
            x[a,result]+=1
        q,_,_=model.forecast(x)
        test=y[:,-1]
        # Forecast BEFORE commitment, revision or any access to test outcomes.
        hits=int((q.argmax(1)==test).sum())
        trajectory.append(hits)
        correct+=hits
        local+=int((predictive(x).argmax(1)==test).sum())
        loss-=float(np.log2(q[np.arange(A),test]).sum())
        distinct+=int((x.sum(1)>0).sum())
        model.commit(x)
        if revise and (t+1)%8==0: model.revise()
    assert model.snapshot(len(order))==model.assignments
    assert model.bank.sum()==len(order)*budget
    return dict(seed=seed,case=case,budget=budget,policy=policy,revise=revise,
        correct=correct,total=len(order)*A,local=local,bits=loss/(len(order)*A),
        breadth=distinct/len(order),ari=adjusted_rand_score(true,model.assignments),
        edits=len(model.edits),classes=len(set(model.assignments)),late=sum(trajectory[48:]))

if __name__=='__main__':
    for seed in range(721,731):
        for case in ('stable','drift','noise'):
            for budget in (4,10):
                for p in ('balanced','gain','full','no_error','no_info','no_novelty'):
                    for r in ([False,True] if p in ('full','balanced') else [False]):
                        print(json.dumps(trial(seed,case,budget,p,r)),flush=True)

"""Environment labels are used only by the simulator and evaluator."""
import json
import numpy as np
from sklearn.metrics import adjusted_rand_score
from world import World,predictive

def experiment(seed,k,case,policy,budget=12,matched=False):
    rng=np.random.default_rng(seed)
    holdout=np.random.default_rng(seed+5271)
    A,Y=8,4
    # Uniform random transition tables. The learner sees only selected samples.
    tables=rng.integers(Y,size=(k,A))
    if case=="near":
        for i in range(1,k,2):
            tables[i]=tables[i-1]
            j=rng.integers(A)
            tables[i,j]=(tables[i,j]+1)%Y
    noise=.30 if case=="noisy" else .08
    # Half the behaviors first appear after an initial learning period.
    order=np.r_[rng.permutation(np.tile(np.arange(k//2),4)),
                rng.permutation(np.tile(np.arange(k),5))]
    model=World(A,Y,policy,seed+9000)
    seen=set()
    pred=[]
    global_counts=np.zeros((A,Y),int)
    hits=np.zeros(4,int)
    held=tp=fp=fn=0
    for i in order:
        # Randomness indexed by action and repeat, shared across policies.
        samples=np.tile(tables[i][:,None],(1,budget))
        samples=(samples+(rng.random(samples.shape)<noise)*rng.integers(1,Y,size=samples.shape))%Y
        test=(tables[i]+(rng.random(A)<noise)*rng.integers(1,Y,size=A))%Y
        x=np.zeros((A,Y),int)
        allowed=None
        if matched:
            allowed=np.ones(A,bool)
            allowed[holdout.choice(A,2,replace=False)]=False
        for _ in range(budget):
            a=model.choose(x,allowed)
            x[a,samples[a,x[a].sum()]]+=1
        mask=~allowed if matched else x.sum(1)==0
        # Simple nearest previous episode by average agreement on common actions.
        if model.trace:
            history=np.stack([v for _,v in model.trace])
            common=(history.sum(2)>0)&(x.sum(1)>0)
            score=((history.argmax(2)==x.argmax(1))&common).sum(1)/(common.sum(1)+1)
            neighbor=history[score.argmax()]
        else: neighbor=x
        mix=model.weights(x)@predictive(np.concatenate((model.bank+x,x[None]))).reshape(len(model.bank)+1,-1)
        j,new=model.commit(x)
        for h,p in enumerate((global_counts,neighbor,model.bank[j],mix.reshape(A,Y))):
            hits[h]+=np.sum(p.argmax(1)[mask]==test[mask])
        held+=int(mask.sum())
        global_counts+=x
        tp+=int(new and i not in seen)
        fp+=int(new and i in seen)
        fn+=int(not new and i not in seen)
        pred.append(j)
        seen.add(i)
    return dict(seed=seed,k=k,case=case,policy=policy,budget=budget,discovered=len(model.bank),
                ari=adjusted_rand_score(order,pred),tp=tp,fp=fp,fn=fn,held=held,
                **dict(zip(('global','nearest','hard','mixture'),map(int,hits))))

if __name__=='__main__':
    for seed in range(61,71):
        for k in (6,18,36):
            for case in ('normal','near','noisy'):
                for policy in ('balanced','gain'):
                    print(json.dumps(experiment(seed,k,case,policy)),flush=True)

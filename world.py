"""Streaming discovery from resettable interventions, without a concept list."""
import json
import numpy as np
from scipy.special import gammaln, softmax

def evidence(c,alpha=.25):
    # Integrated likelihood for ordered observations conditional on probe choices.
    k=c.shape[-1]
    return ((gammaln(c+alpha)-gammaln(alpha)).sum(-1)
            +gammaln(k*alpha)-gammaln(c.sum(-1)+k*alpha)).sum(-1)

def predictive(c,alpha=.25):
    return (c+alpha)/(c.sum(-1,keepdims=True)+c.shape[-1]*alpha)

def entropy(p):
    return -(p*np.log2(p)).sum(-1)

class World:
    def __init__(self,actions,outcomes,policy="gain",seed=1):
        if actions<3 or outcomes<2 or policy not in ("gain","balanced","random","coverage"):
            raise ValueError("invalid shape or policy")
        self.shape=(actions,outcomes)
        self.bank=np.zeros((0,actions,outcomes),int)
        self.policy=policy
        self.rng=np.random.default_rng(seed)
        self.trace=[]

    def weights(self,x):
        # Equal prior weight for each prototype and one unallocated slot.
        if not len(self.bank): return np.ones(1)
        odds=evidence(self.bank+x)-evidence(self.bank)-evidence(x)
        return softmax(np.r_[odds,0.])

    def choose(self,x,allowed=None):
        n=x.sum(axis=1)
        # Always leave two settings untouched for counterfactual evaluation.
        valid=n>0 if np.count_nonzero(n)>=len(n)-2 else np.ones(len(n),bool)
        if allowed is not None: valid=valid & allowed
        if not valid.any(): raise ValueError("no permitted setting")
        if self.policy=="random":
            return int(self.rng.choice(np.flatnonzero(valid)))
        if self.policy=="balanced":
            return int(self.rng.choice(np.flatnonzero(valid & (n==min(n[valid])))))
        w=self.weights(x)
        p=predictive(np.concatenate((self.bank+x,x[None])))
        ig=entropy((w[:,None,None]*p).sum(0))-w@entropy(p)
        # Exploration when no prototype explains the observations.
        score=ig+.35/(1+n)+self.rng.random(len(n))*1e-9
        if self.policy=="coverage":
            # Recover exploration of actions missing from the entire bank.
            score+=.60/np.sqrt(1+self.bank.sum(axis=(0,2)))
        return int(np.argmax(np.where(valid,score,-np.inf)))

    def commit(self,x):
        if not np.issubdtype(x.dtype,np.integer) or x.shape!=self.shape or np.any(x<0) or not x.sum(): raise ValueError("invalid counts")
        weights=self.weights(x)
        j=int(weights.argmax())
        fresh=j==len(self.bank)
        if fresh: self.bank=np.concatenate((self.bank,x[None]))
        else: self.bank[j]+=x
        self.trace.append((j,x.copy()))
        return j,fresh

    def save(self,path):
        np.savez_compressed(path,counts=np.asarray([x for _,x in self.trace],dtype=int).reshape(-1,*self.shape),
                            state=json.dumps(self.rng.bit_generator.state),
                            labels=np.array([j for j,_ in self.trace]),policy=self.policy)

    @classmethod
    def replay(cls,path):
        with np.load(path,allow_pickle=False) as z:
            model=cls(*z["counts"].shape[1:],policy=str(z["policy"]))
            for j,x in zip(z["labels"],z["counts"],strict=True):
                if model.commit(x)[0]!=j: raise ValueError("replay diverged")
            model.rng.bit_generator.state=json.loads(str(z["state"]))
        return model

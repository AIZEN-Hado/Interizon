"""Full-action exploration and reversible episode assignments."""
import numpy as np
from world import World,evidence,predictive,entropy

class Explorer(World):
    def __init__(self,shape,policy,seed):
        super().__init__(*shape,seed=seed)
        if policy not in {"gain","balanced","random","full","no_error","no_info","no_novelty","value"}:
            raise ValueError("unknown strategy")
        self.strategy=policy
        self.error=np.zeros(shape[0])
        self.assignments=[]
        self.edits=[]

    def forecast(self,x):
        w=self.weights(x)
        p=predictive(np.concatenate((self.bank+x,x[None])))
        q=(w[:,None,None]*p).sum(axis=0)
        return q,entropy(q)-w@entropy(p),w

    def select(self,x):
        q,info,w=self.forecast(x)
        n=x.sum(axis=1)
        s=self.strategy
        if s=="value": score=self.value(x,w)
        elif s=='balanced': score=-n
        elif s=='random': score=np.zeros_like(n)
        elif s=='gain': score=info+.35/(1+n)
        else:
            # Prospect of a new class increases the value of breadth.
            novelty=(1+.6/np.sqrt(1+self.bank.sum(axis=(0,2))))/(1+n)
            surprise=self.error/(1+n)
            score=(info if s!='no_info' else 0)+(
                (.25+.65*w[-1])*novelty if s!='no_novelty' else 0)+(
                .65*surprise if s!='no_error' else 0)
        a=int(np.argmax(score+self.rng.random(len(n))*1e-9))
        return a,q[a]

    def feedback(self,a,y,prior):
        # Positive excess Brier loss above its predicted expectation.
        excess=2*(prior@prior-prior[y])
        self.error[a]=.8*self.error[a]+.2*max(0,excess)

    def commit(self,x):
        j,fresh=super().commit(x)
        self.assignments.append(j)
        return j,fresh

    def revise(self,window=16):
        for i in range(max(0,len(self.trace)-window),len(self.trace)):
            old=self.assignments[i]
            x=self.trace[i][1]
            self.bank[old]-=x
            odds=evidence(self.bank+x)-evidence(self.bank)-evidence(x)
            j=int(np.argmax(odds))
            if odds[j]<0 and self.bank[old].any():
                j=len(self.bank)
            if max(0,odds.max())-odds[old] <= 1e-8:
                j=old
            if j!=old:
                self.edits.append((len(self.trace),i,old,j))
                self.assignments[i]=j
            if j==len(self.bank):
                self.bank=np.concatenate((self.bank,x[None]))
            else:
                self.bank[j]+=x
        # Keep identifiers stable. Empty slots must not enter predictions.

    def weights(self,x):
        if not len(self.bank): return np.ones(1)
        from scipy.special import softmax
        odds=evidence(self.bank+x)-evidence(self.bank)-evidence(x)
        odds[self.bank.sum(axis=(1,2))==0]=-np.inf
        return softmax(np.r_[odds,0.])

    def snapshot(self,step):
        if step<0 or step>len(self.trace): raise ValueError("bad cutoff")
        labels=[j for j,_ in self.trace[:step]]
        for t,i,old,new in self.edits:
            if t<=step:
                assert labels[i]==old
                labels[i]=new
        return labels

    def save(self,path):
        import json
        np.savez_compressed(path,counts=np.asarray([x for _,x in self.trace],int).reshape(-1,*self.shape),
            labels=np.array([j for j,_ in self.trace],int),edits=np.array(self.edits,int).reshape(-1,4),
            strategy=self.strategy,error=self.error,state=json.dumps(self.rng.bit_generator.state),
            slots=len(self.bank))

    @classmethod
    def replay(cls,path):
        import json
        with np.load(path,allow_pickle=False) as f:
            model=cls(f["counts"].shape[1:],str(f["strategy"]),0)
            model.trace=list(zip(f["labels"].tolist(),f["counts"],strict=True))
            model.edits=list(map(tuple,f["edits"].tolist()))
            model.assignments=model.snapshot(len(model.trace))
            model.bank=np.zeros((int(f["slots"]),*model.shape),int)
            for j,(_,x) in zip(model.assignments,model.trace,strict=True): model.bank[j]+=x
            model.error=f["error"]
            model.rng.bit_generator.state=json.loads(str(f["state"]))
        return model

    def value(self,x,w):
        # Joint distribution of probe a and future result b under each hypothesis.
        c=np.concatenate((self.bank+x,x[None]))
        p=predictive(c)
        k,a,y=p.shape
        flat=p.reshape(k,-1)
        joint=((flat.T*w)@flat).reshape(a,y,a,y)
        # Same-action samples share an uncertain categorical probability vector.
        for i in range(a):
            v=p[:,i]
            weight=w/(c[:,i].sum(1)+1+y*.25)
            joint[i,:,i,:]+=np.diag(weight@v)-(v.T*weight)@v
        return joint.max(axis=3).sum(axis=(1,2))/a

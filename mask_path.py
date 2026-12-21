"""Max-marginal decoding. Works on consecutive shared readings only."""
import numpy as np
from burst import run

MASKS=np.array([m for m in range(64) if m.bit_count()<=2])

def proposals(t,persistent=True,entry=2.55,stay=.45):
    if any(a[3]!=b[0] for a,b in zip(t,t[1:])):
        raise ValueError("shared readings required")
    counts=np.full((7,64),.25)
    for x,p,_,y in t:counts[p,x^y]+=1
    states=np.array([t[0][0]]+[r[3] for r in t])[:,None]^MASKS
    delta=states[:-1,:,None]^states[1:,None,:]
    score=np.log(counts)[np.array([r[1] for r in t])[:,None,None],delta]
    active=MASKS[None,:]!=0
    if persistent:
        score-=active*(stay+entry*(MASKS[:,None]!=MASKS[None,:]))
    else: score-=2.5*active
    f=np.full(states.shape,-np.inf)
    f[0,0]=0
    for i,s in enumerate(score): f[i+1]=(f[i,:,None]+s).max(axis=0)
    b=np.zeros_like(f)
    for i in range(len(t)-1,-1,-1): b[i]=(score[i]+b[i+1,None,:]).max(axis=1)
    v=f[1:]+b[1:]
    top=np.partition(v,-2,axis=1)[:,-2:]
    return MASKS[v.argmax(axis=1)],top[:,1]-top[:,0]

def recover(t,persistent=True,margin=1.5,entry=2.55,stay=.45):
    masks,gaps=proposals(t,persistent,entry,stay)
    path=[t[0][0]]
    for (_,_,_,y),m,g in zip(t,masks,gaps,strict=True):
        path.append(y^int(m) if g>margin else y)
    return [(path[i],p,a,path[i+1]) for i,(_,p,a,_) in enumerate(t)]

if __name__=='__main__':
    run(6201,40,{'independent':lambda t:recover(t,False,0),
                 'persistent':lambda t:recover(t,True,0),'cautious':recover})

import sys,pickle,time
from pathlib import Path
import numpy as np
from blame206 import FEATURES,changes,ties
from load206 import pairs
def build(work):
    """One problem per version jump: sparse memory-change links with features, and the truth."""
    out=[]
    for m,rows in pairs(Path(work)/'runs'):
        if len(rows)<8: continue
        a,b=(Path(work)/'site'/f"{m['name']}-{m[k]}" for k in 'ab')
        edits=changes(a,b,{f for r in rows for f in r['lines']});T=ties(rows,edits);n=len(rows)
        hits=np.zeros(len(edits))
        for t in T:
            for h,k in t: hits[h]+=k==0
        M,H,X=[],[],[]
        for i,t in enumerate(T):
            size=np.log1p(sum(len(v) for v in rows[i]['lines'].values()))/8
            for h,k in t:
                d=edits[h]['x'];v=[float(k==0),float(k==1),float(k==2)]+[d[z] for z in FEATURES[3:14]]+[hits[h]/n,1/(1+hits[h]),size]
                M.append(i);H.append(h);X.append(v)
        out.append(dict(m,n=n,dead=np.array([r['dead'] for r in rows]),M=np.array(M,int),H=np.array(H,int),X=np.array(X,float).reshape(-1,len(FEATURES)),
            files=[c['file'] for c in edits],funcs=[c['file']+':'+c['function'] for c in edits],names=[r['name'] for r in rows],module=[r['module'] for r in rows]))
    return out
if __name__=='__main__':
    t=time.time();P=build(sys.argv[1]);pickle.dump(P,open(sys.argv[2],'wb'))
    tot=np.zeros(5)
    for p in P:
        d=p['dead'];hit=np.zeros(p['n'],bool);hit[p['M'][p['X'][:,0]==1]]=1;near=np.zeros(p['n'],bool);near[p['M'][p['X'][:,2]==0]]=1;any_=np.zeros(p['n'],bool);any_[p['M']]=1
        tot+=[p['n'],d.sum(),(d&hit).sum(),(d&near).sum(),(d&any_).sum()]
        if len(sys.argv)>3: print(p['name'],p['a'],p['b'],p['n'],'dead',d.sum(),'| ran edited lines',hit.sum(),'of dead',(d&hit).sum(),'| edited function',near.sum(),(d&near).sum(),'| any',any_.sum(),(d&any_).sum())
    print(tot,round(time.time()-t),'s')

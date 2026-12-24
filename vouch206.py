"""Memories testify about each other through the edits they ran through.

Memory m breaks unless it survives every edit h it is tied to:
    P(m breaks) = 1 - (1-leak) * prod_h (1 - sigmoid(w.x_mh + u_h + v_function(h) + s_file(h) + g))
w is learned from other projects. u, v, s, g start at 0 with learned-scale Gaussian
priors and are refitted after every batch of rechecks, so one broken memory raises
the suspicion of everything sharing its edits, and one intact memory lowers it.
"""
import numpy as np
from scipy.optimize import minimize

sig=lambda z:1/(1+np.exp(-np.clip(z,-30,30)))

def survive(p,score,leak):
    """log probability that each memory survives, given a score per tie"""
    q=sig(score)
    return np.bincount(p['M'],np.log1p(-np.minimum(q,1-1e-9)),p['n'])+np.log1p(-leak),q

def loss(logs,y,w):
    s=np.minimum(logs,-1e-9);dead=np.log(-np.expm1(s))
    value=-(w*np.where(y,dead,s)).sum()
    slope=-w*np.where(y,-np.exp(s)/(-np.expm1(s)),1.)        # d value / d log-survival
    return value,slope

def learn(problems,ridge=1.):
    """Weights w (last entry: intercept) and leak, by maximum likelihood; each project counts alike."""
    k=problems[0]['X'].shape[1]
    count={}
    for p in problems: count[p['name']]=count.get(p['name'],0)+p['n']
    scale=[(p['n']/count[p['name']])**0 * min(1.,(300/count[p['name']])**.5) for p in problems]
    def f(t):
        w,b,l=t[:k],t[k],sig(t[k+1]);total=.5*ridge*(w@w);grad=np.zeros(k+2);grad[:k]=ridge*w
        for p,c in zip(problems,scale):
            logs,q=survive(p,p['X']@w+b,l);v,s=loss(logs,p['dead'],c)
            total+=v;d=-q*s[p['M']]
            grad[:k]+=p['X'].T@d;grad[k]+=d.sum();grad[k+1]+=-(s*l).sum()
        return total,grad
    t0=np.zeros(k+2);t0[k]=-4;t0[k+1]=-6
    t=minimize(f,t0,jac=True,method='L-BFGS-B',bounds=[(None,None)]*(k+1)+[(-9,-3)],options=dict(maxiter=300)).x
    return dict(w=t[:k],b=t[k],leak=sig(t[k+1]))

class Vouch:
    """scales: prior standard deviation of the edit, function, file and project effects."""
    def __init__(self,p,model,scales=(1.,1.,.5,.5)):
        self.p=p;self.base=p['X']@model['w']+model['b'];self.leak=model['leak'];H=p['H'];m=len(p['files'])
        ids=lambda names:np.unique(names,return_inverse=True)[1] if m else np.zeros(0,int)
        groups=[np.arange(m),ids(p['funcs']),ids(p['files']),np.zeros(m,int)]
        self.index=[];self.sd=[];at=0
        for g,s in zip(groups,scales):
            if s<=0 or not m: continue
            size=g.max()+1;self.index.append(at+g[H]);self.sd+=[s]*size;at+=size
        self.sd=np.array(self.sd);self.t=np.zeros(at)
    def risk(self):
        z=self.base+sum((self.t[i] for i in self.index),0.)
        return -np.expm1(survive(self.p,z,self.leak)[0])
    def witness(self,seen):
        """Refit the shared effects to every recheck so far."""
        if not len(self.t): return
        p=self.p;w=np.zeros(p['n']);w[seen]=1
        def f(t):
            z=self.base+sum((t[i] for i in self.index),0.)
            logs,q=survive(p,z,self.leak);v,s=loss(logs,p['dead'],w);d=-q*s[p['M']];g=t/self.sd**2
            for i in self.index: g+=np.bincount(i,d,len(t))
            return v+.5*((t/self.sd)**2).sum(),g
        self.t=minimize(f,self.t,jac=True,method='L-BFGS-B',options=dict(maxiter=60)).x

def order_static(score,seed=0):
    return np.lexsort((np.random.default_rng(seed).random(len(score)),-np.asarray(score,float)))

def order_vouch(p,model,scales,batch=None,seed=0):
    """Recheck order; after each batch the engine learns only from memories already rechecked."""
    v=Vouch(p,model,scales);left=np.ones(p['n'],bool);out=[];noise=np.random.default_rng(seed).random(p['n'])*1e-9
    batch=batch or max(1,round(p['n']*.01))
    while left.any():
        r=v.risk()+noise;r[~left]=-1;pick=np.argsort(-r)[:min(batch,left.sum())]
        out+=list(pick);left[pick]=False
        if p['dead'][pick].any() or len(out)<p['n']*.5: v.witness(np.array(out))
    return np.array(out)

def order_neighbour(p,score,batch=None,seed=0):
    """Simple rival: after a find, next check whatever shares most edited lines with what broke and least with what held."""
    n=p['n'];keep=p['X'][:,0]==1;m=len(p['files']);A=np.zeros((n,m));A[p['M'][keep],p['H'][keep]]=1
    A*=np.log((n+1)/(A.sum(0)+1))+.1;A/=np.linalg.norm(A,axis=1,keepdims=True)+1e-9;K=A@A.T
    rank=np.argsort(np.argsort(np.asarray(score,float)+np.random.default_rng(seed).random(n)*1e-9))/n
    left=np.ones(n,bool);out=[];sign=np.zeros(n);batch=batch or max(1,round(n*.01))
    while left.any():
        dead=sign>0
        s=rank+(2*K[:,dead].max(1) if dead.any() else 0)-(.5*K[:,sign<0].max(1) if (sign<0).any() else 0)
        s=np.where(left,s,-9);pick=np.argsort(-s)[:min(batch,left.sum())]
        out+=list(pick);left[pick]=False;sign[pick]=np.where(p['dead'][pick],1,-1)
    return np.array(out)

def found(p,order,shares=(.02,.05,.1,.2,.3)):
    d=np.cumsum(p['dead'][order])/p['dead'].sum();n=p['n']
    at=lambda s:d[max(1,int(np.ceil(s*n)))-1]
    return [at(s) for s in shares]+[(np.searchsorted(d,.8-1e-9)+1)/n,(np.searchsorted(d,1-1e-9)+1)/n]

"""Testimony engine: rechecking one memory updates belief about the others.

    logit P(memory m is broken) = prior(m) + f(m),   f ~ Gaussian process(0, amp * K)
prior: noisy-or over the edits m ran through, learned on other projects (vouch206.learn)
K:     cosine similarity of the edited blocks two memories both executed, rare blocks weighing more
After each batch of rechecks f is refitted (Laplace), so evidence flows between
memories that share edits. The remaining risk estimates how many are still broken.
"""
import numpy as np
from scipy.linalg import cho_factor,cho_solve
from vouch206 import Vouch,sig

def kernel(p):
    n=p['n'];keep=p['X'][:,0]==1;A=np.zeros((n,len(p['files'])));A[p['M'][keep],p['H'][keep]]=1
    A*=np.log((n+1)/(A.sum(0)+1))+.1;A/=np.linalg.norm(A,axis=1,keepdims=True)+1e-9
    return A@A.T

def refit(K,mu,y,g):
    """alpha with f = K alpha at the mode of the posterior"""
    for _ in range(15):
        f=K@g;q=sig(mu+f);W=np.maximum(q*(1-q),1e-6);r=np.sqrt(W);b=W*f+y-q
        c=cho_factor(np.eye(len(y))+r[:,None]*K*r[None],check_finite=False)
        new=b-r*cho_solve(c,r*(K@b),check_finite=False);step=np.abs(new-g).max();g=new
        if step<1e-3: break
    return g,(r,c)

def run(p,prior,amp=16.,step=.01,seed=0,K=None,common=0.):
    """Recheck order and, after each batch, (number checked, number found, estimated still broken)."""
    n=p['n'];r=np.clip(prior,1e-4,.9);mu=np.log(r/(1-r));K=amp*(kernel(p) if K is None else K)+common
    left=np.ones(n,bool);out=[];g=np.zeros(0);z=mu.copy();var=np.diag(K).copy();trace=[];noise=np.random.default_rng(seed).random(n)*1e-9
    batch=max(1,round(n*step));truth=p['dead'].astype(float)
    while left.any():
        s=np.where(left,z+noise,-1e9);pick=np.argsort(-s)[:min(batch,left.sum())];out+=list(pick);left[pick]=False;o=np.array(out)
        if len(o)<=.7*n:
            g,(w,c)=refit(K[np.ix_(o,o)],mu[o],truth[o],np.concatenate([g,np.zeros(len(o)-len(g))]))
            z=mu+K[:,o]@g
            if len(o)<=.7*n:
                v=cho_solve(c,w[:,None]*K[np.ix_(o,np.flatnonzero(left))],check_finite=False) if left.any() else np.zeros((len(o),0))
                var=np.zeros(n);u=np.flatnonzero(left);var[u]=np.maximum(K[u,u]-(K[np.ix_(o,u)]*(w[:,None]*v)).sum(0),0)
        rest=float(sig(z[left]/np.sqrt(1+np.pi*var[left]/8)).sum());trace.append((len(o),int(truth[o].sum()),rest))
    return np.array(out),trace

def stop(trace,share=.9,scale=1.):
    """First moment the engine believes it has found at least this share of the broken memories."""
    for k,f,rest in trace:
        if f>=share*(f+scale*rest) and (f>0 or scale*rest<.5): return k,f
    return trace[-1][:2]

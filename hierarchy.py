"""Evaluate permutation coding with train-only learned leaf order.
Payload includes 32-bit leaf IDs for any non-canonical permutation.
"""
import numpy as np
from scipy.cluster.hierarchy import linkage,leaves_list
import json
from time import perf_counter

def measure(a,order,metadata):
    start=perf_counter()
    x=a[:,order]
    count=np.zeros(len(a),dtype=np.int64)
    # Count mixed internal nodes. Each costs 4 additional bits over a single terminal.
    while x.shape[1]>1:
        l,r=x[:,::2],x[:,1::2]
        x=np.where(l==r,l,4)
        count+=(x==4).sum(axis=1)
    sizes=(1+np.minimum(2*a.shape[1],3+4*count)+7)//8
    assert np.array_equal(a[:,order][:,np.argsort(order)],a)
    return {"bytes":int(sizes.sum()+metadata),"estimate_ms":round(1000*(perf_counter()-start),3)}

def trial(noise,seed=71):
    rng=np.random.default_rng(seed)
    n=1024
    # Latent clusters of 32 leaves are shuffled before any model sees them.
    latent=rng.permutation(n)//32
    x=rng.integers(0,2,(1000,32),dtype=np.uint8)[:,latent]
    x^=(rng.random(x.shape)<noise).astype(np.uint8)
    x+=1
    train,test=x[:700],x[700:]
    start=perf_counter()
    order=leaves_list(linkage(train.T,method="average",metric="hamming"))
    fit=perf_counter()-start
    return {"noise":noise,"flat_bytes":len(test)*n//4,
            "fixed":measure(test,np.arange(n),0),
            "random":measure(test,rng.permutation(n),4*n),
            "oracle":measure(test,np.argsort(latent),4*n),
            "learned":measure(test,order,4*n),"fit_seconds":round(fit,4)}

if __name__=="__main__":
    print(json.dumps([trial(n) for n in (0,.01,.1,.5)],indent=2))

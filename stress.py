"""Distribution shifts and ordinary compression controls."""
import zlib,json
import numpy as np
from mdl import fit,encode,decode,planes

def compressed(a):
    raw=b''.join(np.packbits(p).tobytes() for p in planes(a))
    return len(zlib.compress(raw,9))+1

def run(seed,scenario):
    rng=np.random.default_rng(seed)
    groups=rng.permutation(1024)//32
    if scenario=='uneven':
        groups=rng.integers(0,32,1024)
    x=rng.integers(0,2,(1000,32),dtype=np.uint8)[:,groups]
    x^=(rng.random(x.shape)<.1).astype(np.uint8)
    x+=1
    if scenario=='four':
        mask=rng.random(x.shape)<.05
        x[mask]=rng.choice([0,3],int(mask.sum()))
    train,test=x[:700],x[700:]
    b,order=fit(train,len(test))
    if scenario=='shift':
        test=test[:,rng.permutation(1024)]
    blob=encode(test,b,order)
    assert np.array_equal(decode(blob,test.shape),test)
    plain=encode(test,0,None)
    return dict(seed=seed,scenario=scenario,block=b,learned=len(blob),
                flat=len(plain),guarded=min(len(blob),len(plain)),
                zlib=compressed(test),ordered_zlib=compressed(test[:,order])+4096
                if order is not None else compressed(test))

if __name__=="__main__":
    for seed in range(71,76):
        for case in ("aligned","uneven","shift","four"):
            print(json.dumps(run(seed,case)),flush=True)

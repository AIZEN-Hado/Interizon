"""Minimum description length selection over a finite family of exact codes.
Fixed shape known to both sides. No per-row offsets. Stream supports replay.
"""
import math,json
import numpy as np
from scipy.cluster.hierarchy import linkage,leaves_list

# Map positive and negative to low bit alone. Preserve unknown and conflict.
MAP=np.array([2,0,1,3],dtype=np.uint8)
INV=np.argsort(MAP).astype(np.uint8)
SIZES=(0,8,16,32,64)
WIDTH={b:np.array([(math.comb(b,k)-1).bit_length() for k in range(b+1)])
       for b in SIZES if b}

def planes(a):
    x=MAP[a]
    return [x&1] + ([x>>1] if x.max()>1 else [])

def estimate(a,b):
    total=0
    for p in planes(a):
        if not b: total+=p.size
        else:
            k=p.reshape(-1,b).sum(axis=1)
            total+=int((b.bit_length()+WIDTH[b][k]).sum())
    return 1+(total+7)//8

def encode(a,b,order):
    """One header byte, optional uint32 permutation, bit-packed payload."""
    ps=planes(a if order is None else a[:,order])
    head=bytes([SIZES.index(b)+8*(len(ps)-1)+16*(order is not None)])
    if order is not None: head+=order.astype('<u4').tobytes()
    parts=[]
    for p in ps:
        if not b:
            parts.append(''.join(map(str,p.ravel().tolist())))
            continue
        for block in p.reshape(-1,b):
            loc=np.flatnonzero(block).tolist()
            k=len(loc)
            parts.append(format(k,f'0{b.bit_length()}b'))
            width=WIDTH[b][k]
            if width:
                rank=sum(math.comb(pos,i) for i,pos in enumerate(loc,1))
                parts.append(format(rank,f'0{width}b'))
    bits=''.join(parts)
    return head+np.packbits(np.frombuffer(bits.encode(),dtype=np.uint8)&1).tobytes()

def decode(data,shape):
    h=data[0]
    b=SIZES[h&7]
    order=None
    start=1
    if h&16:
        order=np.frombuffer(data,dtype='<u4',offset=1,count=shape[1])
        start+=4*shape[1]
    bits=''.join(f'{x:08b}' for x in data[start:])
    pos=0
    out=np.zeros(math.prod(shape),dtype=np.uint8)
    def read(n):
        nonlocal pos
        pos+=n
        return int(bits[pos-n:pos],2) if n else 0
    for plane in range(1+bool(h&8)):
        if not b:
            out|=(np.frombuffer(bits[pos:pos+out.size].encode(),dtype=np.uint8)&1)<<plane
            pos+=out.size
            continue
        for offset in range(0,out.size,b):
            k=read(b.bit_length())
            rank=read(WIDTH[b][k])
            if rank>=math.comb(b,k): raise ValueError("invalid rank")
            j=b-1
            for i in range(k,0,-1):
                while math.comb(j,i)>rank: j-=1
                out[offset+j]|=1<<plane
                rank-=math.comb(j,i)
                j-=1
    result=INV[out.reshape(shape)]
    return result if order is None else result[:,np.argsort(order)]

def fit(train,rows):
    n=train.shape[1]
    perm=leaves_list(linkage(train.T,method='average',metric='hamming'))
    trials=[]
    for order in [None,perm]:
        a=train if order is None else train[:,order]
        for b in SIZES:
            cost=(estimate(a,b)-1)*rows/len(train)+(0 if order is None else 4*n)
            trials.append((cost,b,order))
    return min(trials,key=lambda x:x[0])[1:]

def trial(seed,noise):
    rng=np.random.default_rng(seed)
    groups=rng.permutation(1024)//32
    x=rng.integers(0,2,(1000,32),dtype=np.uint8)[:,groups]
    x^=(rng.random(x.shape)<noise).astype(np.uint8)
    x+=1
    train,test=x[:700],x[700:]
    b,order=fit(train,len(test))
    data=encode(test,b,order)
    assert len(data)==estimate(test if order is None else test[:,order],b)+(4096 if order is not None else 0)
    assert np.array_equal(decode(data,test.shape),test)
    return dict(seed=seed,noise=noise,block=b,permuted=order is not None,
                payload=len(data),flat=test.size//8,checked=test.size)

if __name__=='__main__':
    for seed in range(71,76):
        for noise in (0,.01,.1,.5):
            print(json.dumps(trial(seed,noise)),flush=True)

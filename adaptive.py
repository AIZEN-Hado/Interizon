"""Lossless snapshot archive for trusted inputs, with versioned variable-size groups."""
from dataclasses import dataclass
from time import perf_counter
import struct
import zlib
import numpy as np
from scipy.spatial.distance import pdist
from scipy.cluster.hierarchy import linkage,fcluster
from mdl import MAP,INV

# Order codes by first member. Membership stays in canonical column coordinates.
def learn(x):
    labels=fcluster(linkage(x.T,method="average",metric="hamming"),.30,"distance")
    _,first,inv=np.unique(labels,return_index=True,return_inverse=True)
    return np.argsort(np.argsort(first))[inv].astype("<u2")

def pack(x):
    return np.packbits(x).tobytes()

def compress(raw):
    return zlib.compress(raw,6)

def bits(buf,shape):
    return np.unpackbits(np.frombuffer(buf,dtype=np.uint8),count=int(np.prod(shape))).reshape(shape)

def transform(x,g):
    # Per-row majority of the low bit in each group. Ties predict zero.
    order=np.argsort(g,kind="stable")
    start=np.r_[0,np.flatnonzero(np.diff(g[order]))+1]
    sizes=np.diff(np.r_[start,len(g)])
    sums=np.add.reduceat(x[:,order],start,axis=1)
    centers=(2*sums>sizes).astype(np.uint8)
    errors=x^centers[:,g]
    return centers,errors

def baseline(lo,hi):
    raw=pack(lo)+(pack(hi) if hi is not None else b"")
    return min([(0,raw),(1,compress(raw))],key=lambda t:len(t[1]))

def grouped(lo,hi,g,ordered=False):
    if ordered:
        perm=np.argsort(g,kind="stable")
        raw=pack(lo[:,perm])+(pack(hi[:,perm]) if hi is not None else b"")
        return (2,compress(raw)),None,False
    centers,err=transform(lo,g)
    raw=pack(centers)+pack(err)+(pack(hi) if hi is not None else b"")
    # A merge need not increase within-group error.
    merge = 1<centers.shape[1]<=128 and np.min(pdist(centers.T,"hamming"))<.08
    return (3,compress(raw)),float(err.mean()),merge

HEADER=struct.Struct("<4sII")
FRAME=struct.Struct("<BIII")  # mode, version, new membership length, data length

@dataclass
class Layout:
    groups:np.ndarray
    version:int
    reference:float

class Archive:
    def __init__(self,shape,policy="adaptive"):
        if policy not in ("plain","ordered","frozen","always","adaptive","delta","hybrid","reorder"):
            raise ValueError(policy)
        if not 1<=shape[1]<=65535 or shape[0]<1: raise ValueError(shape)
        self.shape=shape
        self.policy=policy
        self.data=bytearray(HEADER.pack(b"BL01",*shape))
        self.catalog={}
        self.active=None
        self.stats=[]
        self.previous=None
        self.retry=0

    def append(self,x):
        tic=perf_counter()
        if x.shape!=self.shape or x.dtype!=np.uint8 or x.max()>3: raise ValueError("invalid states")
        a=MAP[x]
        lo=a&1
        hi=a>>1 if a.max()>1 else None
        ordered=self.policy in ("ordered","reorder")
        temporal=self.policy in ("hybrid","delta")
        simple=baseline(lo,hi)
        best=simple
        if temporal and self.previous is not None:
            diff=a^self.previous
            code,buf=baseline(diff&1,diff>>1 if diff.max()>1 else None)
            if len(buf)<len(best[1]):
                best=(8+code+4*int(diff.max()>1),buf)
        if temporal: self.previous=a
        version=0
        overhead=b""
        old=self.active
        err=None
        merge=False
        # Skip speculative clustering for very small temporal deltas.
        skip=best[0]>=8 and len(best[1])<.5*len(simple[1])
        if old is not None and not skip:
            opt,err,merge=grouped(lo,hi,old.groups,ordered)
            if len(opt[1])<len(best[1]): best,version=opt,old.version
        refresh=(self.policy in ("always","reorder") or (not self.stats and self.policy not in ("plain","delta"))
                 or (self.policy=="hybrid" and not skip and len(self.stats)>=self.retry and
                     (old is None or err>old.reference+.04 or merge))
                 or (self.policy=="adaptive" and
                     ((old is None and len(self.stats)%4==0) or
                      (old is not None and err>old.reference+.04))))
        if refresh:
            g=learn(a)
            key=g.tobytes()
            vid=self.catalog.get(key,len(self.catalog)+1)
            meta=b"" if key in self.catalog else compress(key)
            candidate,rate,_=grouped(lo,hi,g,ordered)
            if self.policy in ("always","reorder"):
                best,version=simple,0
            if len(candidate[1])+len(meta)<len(best[1]):
                best,version,overhead=candidate,vid,meta
                self.catalog[key]=vid
                self.active=Layout(g,vid,rate)
            elif self.policy in ("always","reorder"):
                self.active=None
            elif self.policy=="hybrid":
                self.retry=len(self.stats)+3
        mode,payload=best
        self.data.extend(FRAME.pack(mode+(4 if mode<8 and hi is not None else 0),version,len(overhead),len(payload)))
        self.data.extend(overhead)
        self.data.extend(payload)
        self.stats.append(dict(fit=int(refresh),version=version,mode=mode,
            metadata=len(overhead),frame=len(payload)+len(overhead)+FRAME.size,
            groups=int(self.active.groups.max())+1 if self.active else 0,
            ms=(perf_counter()-tic)*1000))

def restore(data):
    magic,r,c=HEADER.unpack_from(data)
    if magic!=b"BL01": raise ValueError("bad archive")
    versions={}
    previous=None
    p=HEADER.size
    n=(r*c+7)//8
    while p<len(data):
        flags,version,m,l=FRAME.unpack_from(data,p)
        p+=FRAME.size
        if p+m+l>len(data): raise ValueError("truncated frame")
        if m:
            g=np.frombuffer(zlib.decompress(data[p:p+m]),dtype="<u2")
            if len(g)!=c or version in versions: raise ValueError("bad layout")
            versions[version]=g
        p+=m
        payload=data[p:p+l]
        p+=l
        mode=flags&3
        raw=zlib.decompress(payload) if mode else payload
        offset=0
        if mode>=2: g=versions[version]
        if mode==3:
            k=int(g.max())+1
            offset=(r*k+7)//8
            centers=bits(raw[:offset],(r,k))
        x=bits(raw[offset:offset+n],(r,c))
        if mode==3: x^=centers[:,g]
        if flags&4: x|=bits(raw[offset+n:],(r,c))<<1
        if mode==2: x=x[:,np.argsort(np.argsort(g,kind="stable"))]
        if flags&8:
            if previous is None: raise ValueError("delta without a base")
            x^=previous
        previous=x
        yield INV[x]

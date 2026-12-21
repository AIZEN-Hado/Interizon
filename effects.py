"""Online observation profiles. Opaque phrase keys receive no class labels."""
from collections import Counter, defaultdict
import re
import numpy as np

class Profiles:
    def __init__(self):
        self.rows=defaultdict(Counter)

    def observe(self,text,context,types,before,after):
        """An episode with two marked arguments and optional sensor readings."""
        match=re.fullmatch(r"(\w+) (.+) (\w+)",text)
        if not match: raise ValueError("expected two marked arguments")
        left,phrase,right=match.groups()
        row=self.rows[phrase]
        row["context",context]+=1
        row["role",types[left],types[right]]+=1
        if after is not None:
            for field in before.keys() & after.keys():
                d=after[field]-before[field]
                if d:
                    row["change",field]+=1
                    row["signed",field,1 if d>0 else -1]+=1

    def matrix(self,phrases):
        keys=sorted({key for p in phrases for key in self.rows[p]})
        x=np.array([[self.rows[p][k] for k in keys] for p in phrases],float)
        return {v:x[:,[k[0]==v for k in keys]] for v in ("context","role","change","signed")}

def distributions(x):
    mass=x.sum(axis=1,keepdims=True)
    # Sparse evidence receives less influence. Empty views give no match.
    return np.sqrt(x/(mass+3))

def score(views,n,channels):
    """Rows 0..n-1 index reference phrases. Other rows query those phrases."""
    out=np.zeros((len(views["role"])-n,n))
    for k in channels:
        f=distributions(views[k])
        out+=f[n:]@f[:n].T
    return out

def decode(scores,margin=0.0):
    rank=np.argsort(-scores,axis=1,kind="stable")
    winner=rank[:,0]
    gaps=np.take_along_axis(scores,rank[:,:2],axis=1)
    return np.where(gaps[:,0]-gaps[:,1]>margin,winner,-1)

def calibrate(probes):
    """Each channel has independent known moves, as (expected, measured) pairs.
    Require at least 9 nonzero probes and 8/9 agreement, otherwise mask it.
    """
    orientation={}
    for field,pairs in probes.items():
        votes=[1 if expected*measured>0 else -1 for expected,measured in pairs
               if expected and measured]
        net=sum(votes)
        orientation[field]=(1 if net>0 else -1) if (
            len(votes)>=9 and 9*abs(net)>=7*len(votes)) else 0
    return orientation

def canonical_after(before,after,orientation):
    if after is None: return None
    return {k:before[k]+orientation[k]*(v-before[k])
            for k,v in after.items() if k in before and orientation.get(k,0)}

def bracket(start,end):
    """Keep only channels on which both probe windows agree."""
    return {field:sign if end.get(field)==sign else 0 for field,sign in start.items()}

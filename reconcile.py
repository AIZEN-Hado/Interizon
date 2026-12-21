from noisy import sweep,raw
from collections import Counter,defaultdict

def streams(t):
    # Treat the input and output as two candidate histories, no oracle.
    return [[(z[i],p,a,z[i+1]) for i,(_,p,a,_) in enumerate(t)]
            for z in ([r[0] for r in t]+[t[-1][-1]], [t[0][0]]+[r[-1] for r in t])]

def inconsistency(t):
    counts=defaultdict(Counter)
    for x,p,_,y in t: counts[p][x^y]+=1
    return sum(c.total()-max(c.values()) for c in counts.values())

def reconcile(t):return min(streams(t),key=inconsistency)
if __name__=='__main__':
    sweep(5201,20,[('raw','guided',raw),('fixed','guided',reconcile),
          ('control','balanced',reconcile),('discount','discount',reconcile)],['input','output'])

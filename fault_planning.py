from mask_path import recover
from burst import stream,assess,Blocked,evaluate,environment,Counter,json
from collect_walk import compare

def consensus(t):
    first=recover(t,margin=0)
    second=recover(t,margin=.6,entry=2.4,stay=.1)
    path=[t[0][0]]+[b[3] if a[3]==b[3] else raw[3] for raw,a,b in zip(t,first,second,strict=True)]
    return [(path[i],p,a,path[i+1]) for i,(_,p,a,_) in enumerate(t)]

def filter_rare(t):
    c=Counter((p,x^y) for x,p,_,y in t)
    kept=[r for r in t if c[r[1],r[0]^r[3]]>=3]
    return kept if len(kept)>=8 else t

def experiment():
    for seed in range(6401,6421):
        f=environment(seed)
        for kind in ('clean','single','double','burst'):
            t,truth=stream(seed,kind)
            for name,u in [('raw',t),('filter',filter_rare(t)),('low',recover(t,True,.6,2.4,.1)),('consensus',consensus(t))]:
                stats=assess(t,u,truth) if name!='filter' else {}
                result=evaluate(f,u,seed,Blocked())
                yield dict(kind=kind,method=name,used=len(u),**stats,**result)

if __name__=='__main__':
    for row in experiment():print(json.dumps(row),flush=True)

from noisy import collect,environment,evaluate,Blocked,json
from path_repair import repair

def experiment(seed,kind,modes=('raw','expanded')):
    f=environment(seed)
    t=collect(f,seed,'guided',kind)
    truth=[0]
    for x,p,a,y in t: truth.append(f(truth[-1],p,a))
    for mode in modes:
        u=t if mode=='raw' else repair(t,True,4.0 if mode=='strict' else 2.5)
        fixed=harm=0
        for before,after,target in zip(t,u,truth[1:],strict=True):
            fixed+=int(before[3]!=target and after[3]==target)
            harm+=int(before[3]==target and after[3]!=target)
        yield dict(kind=kind,method=mode,fixed=fixed,harm=harm,
                   **evaluate(f,u,seed,Blocked()))

if __name__=='__main__':
    for seed in range(5401,5421):
        for kind in ('shared','clean'):
            for row in experiment(seed,kind,modes=('raw','expanded')): print(json.dumps(row),flush=True)

import numpy as np,json
from lag import world,simulate,features,changes,fit
from sklearn.tree import DecisionTreeClassifier

def bits(s):
    return (s[:,None]>>np.arange(6))&1

def evaluate(seed,noise,context=True,n=160):
    order,delay=world(seed)
    rng=np.random.default_rng(71000+seed)
    a=rng.integers(7,size=n)
    s=simulate(a,order,delay,context)
    s[1:]^=(rng.random(n)<noise)*(1<<rng.integers(6,size=n))
    code=fit(a,s,'queue')
    events=features(a)[:,code]
    residual=changes(s)^events
    state=bits(s[:-1])
    products=(events[:,:,None]&state[:,None,:]).reshape(n,36)
    use=np.column_stack([np.zeros(n,int),products])
    error=(use[:,:,None]!=residual[:,None,:]).sum(0)
    rule=error.argmin(0)
    # Precompute all event/state combinations for fast rollout.
    combos=np.arange(4096)
    E=bits(combos>>6)
    S=bits(combos%64)
    R=np.column_stack([np.zeros(len(E),int),(E[:,:,None]&S[:,None,:]).reshape(-1,36)])
    tree=np.column_stack([DecisionTreeClassifier(max_depth=2,random_state=7).fit(
        np.column_stack([events,state]),y).predict(np.column_stack([E,S])) for y in residual.T])
    val=np.random.default_rng(80000+seed)
    tests=val.integers(7,size=(64,12))
    actual=np.array([simulate(t,order,delay,context) for t in tests])
    incoming=np.stack([features(t)[:,code] for t in tests])@(1<<np.arange(6))
    for name,secondary in [('queue',np.zeros_like(E)),('tree',tree),('rule',R[:,rule])]:
        table=secondary@(1<<np.arange(6))
        pred=np.zeros(64,dtype=int)
        for e in incoming.T:
            pred=pred^e^table[64*e+pred]
        yield dict(seed=seed,noise=noise,context=context,n=n,method=name,
                   endpoint=int((pred==actual[:,-1]).sum()),terms=int(np.count_nonzero(rule)))
def report(path):
    from collections import Counter
    counts=Counter()
    for line in open(path):
        r=json.loads(line)
        counts[r['context'],r['noise'],r['method']]+=r['endpoint']
    print(counts)
if __name__=='__main__':
    for seed in range(7601,7641):
        for noise in (0,.2):
            for ctx in (False,True):
                for r in evaluate(seed,noise,ctx):print(json.dumps(r))

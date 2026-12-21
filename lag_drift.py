from lag import *
def trial_drift(seed,drift):
    order,delay=world(seed)
    new=delay%3+1 if drift else delay
    rng=np.random.default_rng(seed+50000)
    a=rng.integers(7,size=160)
    X=features(a)
    true=np.argsort(order)
    early=true+6*(delay[true]-1)
    late=true+6*(new[true]-1)
    # Switch at response time, including actions already in flight.
    Y=np.vstack((X[:80,early],X[80:,late]))
    s=np.r_[0,np.bitwise_xor.accumulate(Y.astype(int)@(1<<np.arange(6)))]
    s[1:]^=(rng.random(160)<.2)*(1<<rng.integers(6,size=160))
    mismatch=X[:,:,None]!=changes(s)[:,None,:]
    tests=rng.integers(7,size=(64,12))
    actual=np.array([simulate(t,order,new)[-1] for t in tests])
    parity=np.stack([features(t).sum(0)%2 for t in tests])
    for name,w in [('full',np.ones(160)),('recent',np.arange(160)>=120),
                   ('decay',2.**((np.arange(160)-159)/20))]:
        d=(mismatch*w[:,None,None]).sum(0).reshape(3,6,6)
        i,j=linear_sum_assignment(d.min(0))
        code=np.zeros(6,int)
        code[j]=i+6*d.argmin(0)[i,j]
        pred=parity[:,code]@(1<<np.arange(6))
        yield dict(seed=seed,mode=name,drift=drift,endpoint=int((pred==actual).sum()),
                   recovered=int((code==late).sum()),complete=int(np.array_equal(code,late)))
if __name__=='__main__':
    for seed in range(7801,7841):
        for shift in (False,True):
            for r in trial_drift(seed,shift):print(json.dumps(r))

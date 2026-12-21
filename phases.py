from jitter import *

def last_phase(cost,penalty):
    # cost shape time x group x 3. A switch incurs fixed additive cost.
    v=np.zeros(cost.shape[1:])
    for row in cost:
        v=row+np.minimum(v,v.min(axis=1,keepdims=True)+penalty)
    return v.argmin(axis=1)

def extra(a,obs):
    err=features(a)[:,:,None]!=changes(obs)[:,None,:]
    owners=assignment(err.sum(0))[1]%6
    cost=err.reshape(len(a),3,6,6)[:,:,owners,np.arange(6)].transpose(0,2,1)
    yield 'per_bit',owners+6*last_phase(cost,3),0
    initial=cost[:20].sum(0).argmin(axis=1)
    phase_cost=np.stack([cost[:,np.arange(6),(initial+i)%3].sum(1) for i in range(3)],axis=-1)
    phase=last_phase(phase_cost[:,None,:],6)[0]
    yield 'shared',owners+6*((initial+phase)%3),0

if __name__=='__main__':
    for seed in range(8301,8361):
        for case,key in [('stable','stable'),('shift','shift'),('repeat','repeat'),('repeat','individual')]:
            for r in trial(seed,case,extras=(key,extra)):
                r['case']=key
                print(json.dumps(r))

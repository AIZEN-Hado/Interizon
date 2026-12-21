from phases import *
import itertools

def align(a,obs):
    yield from extra(a,obs)
    err=features(a)[:,:,None]!=changes(obs)[:,None,:]
    owners=assignment(err.sum(0))[1]%6
    cost=err.reshape(len(a),3,6,6)[:,:,owners,np.arange(6)].transpose(0,2,1)
    patterns=np.array([(0,)+p for p in itertools.product(range(3),repeat=5)])
    shifted=(patterns[:,None,:]+np.arange(3)[None,:,None])%3
    loss=sum(cost[:,i,shifted[:,:,i]].astype(float) for i in range(6))
    v=np.zeros(loss.shape[1:])
    for row in loss:
        v=row+np.minimum(v,v.min(axis=1,keepdims=True)+6)
    i,j=np.unravel_index(v.argmin(),v.shape)
    yield 'aligned',owners+6*shifted[i,j],0

if __name__=='__main__':
    for seed in range(8401,8461):
        for case,key in [('stable','stable'),('shift','shift'),('repeat','repeat'),('repeat','individual')]:
            for r in trial(seed,case,extras=(key,align)):
                r['case']=key
                print(json.dumps(r))

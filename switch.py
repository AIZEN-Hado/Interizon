from align import *

def paths(loss,penalty):
    v=np.zeros(loss.shape[1:])
    parents=[]
    for row in loss:
        best=v.argmin(1)
        change=v.min(1,keepdims=True)+penalty
        parents.append(np.where(v>change,best[:,None],np.arange(3)))
        v=row+np.minimum(v,change)
    i=np.arange(len(v))
    j=v.argmin(1)
    result=[]
    for parent in reversed(parents):
        result.append(j)
        j=parent[i,j]
    return v.min(1).argmin(),np.array(result[::-1])

def adapt(a,obs):
    options=dict((m,c) for m,c,_ in align(a,obs))
    for name in ('aligned','per_bit'):yield name,options[name],0
    owner=options['aligned']%6
    err=features(a)[:,:,None]!=changes(obs)[:,None,:]
    cost=err.reshape(len(a),3,6,6)[:,:,owner,np.arange(6)].transpose(0,2,1)
    patterns=np.array([(0,)+p for p in itertools.product(range(3),repeat=5)])
    shifted=(patterns[:,None,:]+np.arange(3)[None,:,None])%3
    loss=sum(cost[:,i,shifted[:,:,i]].astype(float) for i in range(6))
    diff=0
    for parity in (0,1):
        test=np.arange(len(a))%2==parity
        i,phase=paths(loss*(~test)[:,None,None],4)
        _,individual=paths(cost*(~test)[:,None,None],2)
        d1=loss[test,i,phase[test,i]].sum()
        d2=np.take_along_axis(cost[test],individual[test,:,None],axis=2).sum()
        diff+=d1-d2
    yield 'switch',options['per_bit' if diff>0 else 'aligned'],0

if __name__=='__main__':
    for seed in range(8501,8561):
        for case,key in [('stable','stable'),('shift','shift'),('repeat','repeat'),('repeat','individual')]:
            for r in trial(seed,case,extras=(key,adapt)):
                r['case']=key
                print(json.dumps(r))

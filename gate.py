from switch import *

def gate(a,obs):
    options={m:c for m,c,_ in align(a,obs)}
    for m in ('aligned','per_bit'): yield m,options[m],0
    codes=options['aligned']
    err=features(a)[:,:,None]!=changes(obs)[:,None,:]
    d=np.stack([err[:,(codes+6*j)%18,np.arange(6)].sum(1) for j in range(3)],axis=1)
    _,seq=paths(d[:,None,:],6)
    mismatch=d[np.arange(len(a)),seq[:,0]].mean()/6
    yield 'gate',options['per_bit' if mismatch>.14 else 'aligned'],0

if __name__=='__main__':
    for seed in range(8601,8661):
        for case,key,noise in [('stable','stable',.2),('shift','shift',.2),('repeat','repeat',.2),
                               ('repeat','individual',.2),('repeat','noisy',.4)]:
            for r in trial(seed,case,noise=noise,extras=(key,gate)):
                r['case']=key
                print(json.dumps(r))

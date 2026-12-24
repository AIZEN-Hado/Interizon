"""Experiment 206. eval206.py fit TRAIN.pkl MODEL.json | eval206.py test TEST.pkl MODEL.json"""
import json,pickle,sys
import numpy as np
import field206
from vouch206 import Vouch,found,learn,order_neighbour,order_static

AMP,SHARES=16.,(.02,.05,.1,.2,.3)
COLUMNS=['find@2%','find@5%','find@10%','find@20%','find@30%','to find 80%','to find all']

def usable(problems):
    return [p for p in problems if p['n']>=30]

def plain(p):
    X,n=p['X'],p['n'];count=lambda k:np.bincount(p['M'],X[:,k],n);df=np.bincount(p['H'],X[:,0],len(p['files']))
    return {'random order':np.zeros(n),'file changed':(np.bincount(p['M'],minlength=n)>0)*1.,'function changed':((count(0)+count(1))>0)*1.,
            'edited lines ran':(count(0)>0)*1.,'most edits ran':count(0),'rarest edits ran':np.bincount(p['M'],X[:,0]/np.maximum(df[p['H']],1),n)}

def quiet(p,order,gap=.2):
    """Stop once a fifth of the store has been rechecked in a row without a find."""
    d=p['dead'][order];last=-1;g=max(5,int(gap*p['n']))
    for i in range(p['n']):
        if d[i]: last=i
        if i-last>=g: return i+1,int(d[:i+1].sum())
    return p['n'],int(d.sum())

def interval(x,seed=20601):
    x=np.asarray(x,float);r=np.random.default_rng(seed)
    b=[x[r.integers(0,len(x),len(x))].mean() for _ in range(5000)]
    return [round(float(v),3) for v in (x.mean(),*np.quantile(b,(.025,.975)))]

def evaluate(problems,model):
    P=usable(problems);score={};stops={};store={}
    for p in P:
        n,name=p['n'],p['name'];rules=plain(p);prior=Vouch(p,model).risk();order,_=field206.run(p,prior,AMP)
        k,f=quiet(p,order);hit=rules['edited lines ran']>0
        stops.setdefault(name,[]).append([k/n,f,p['dead'].sum(),hit.mean(),(hit&p['dead']).sum()])
        store.setdefault(name,[]).append([p['step'],n,int(p['dead'].sum()),int(hit.sum()),int((hit&p['dead']).sum()),p['gone']])
        if not p['dead'].any(): continue
        row={k:np.mean([found(p,order_static(v,s)) for s in range(20)],0) for k,v in rules.items()}
        row['learned risk, no testimony']=found(p,order_static(prior))
        row['neighbour rule, rarest edits']=found(p,order_neighbour(p,rules['rarest edits ran']))
        row['neighbour rule, learned risk']=found(p,order_neighbour(p,prior))
        row['testimony engine']=found(p,order)
        for k,v in row.items(): score.setdefault(k,{}).setdefault(name,[]).append(v)
    mean={k:{n:np.mean(v,0) for n,v in r.items()} for k,r in score.items()};names=sorted(mean['testimony engine'])
    gap=lambda other,c:interval([mean['testimony engine'][n][c]-mean[other][n][c] for n in names])
    one=np.array([r for v in store.values() for r in v if r[0]==1]);x=[np.array(v,float) for v in stops.values()]
    return dict(projects=len(names),jumps=sum(len(v) for v in score['testimony engine'].values()),
        one_release=dict(memories=int(one[:,1].sum()),broken=int(one[:,2].sum()),share_broken=round(one[:,2].sum()/one[:,1].sum(),4),
            ran_edited_lines=round(one[:,3].sum()/one[:,1].sum(),4),of_those_broken=round(one[:,4].sum()/max(one[:,3].sum(),1),4),broken_that_ran_edited_lines=round(one[:,4].sum()/one[:,2].sum(),4)),
        columns=COLUMNS,rules={k:[round(float(v),3) for v in np.mean(list(r.values()),0)] for k,r in mean.items()},
        engine_minus={k:{'at 10%':gap(k,2),'at 20%':gap(k,3)} for k in mean if k!='testimony engine'},
        by_project_at_20={n:{k:round(float(mean[k][n][3]),3) for k in ('edited lines ran','learned risk, no testimony','neighbour rule, learned risk','testimony engine')}|dict(jumps=len(score['testimony engine'][n]),broken=int(sum(r[2] for r in store[n]))) for n in names},
        stopping=dict(quiet_rule=dict(found=round(sum(v[:,1].sum() for v in x)/sum(v[:,2].sum() for v in x),3),checked=round(float(np.mean([v[:,0].mean() for v in x])),3)),
            recheck_all_edited=dict(found=round(sum(v[:,4].sum() for v in x)/sum(v[:,2].sum() for v in x),3),checked=round(float(np.mean([v[:,3].mean() for v in x])),3))))

if __name__=='__main__':
    problems=pickle.load(open(sys.argv[2],'rb'))
    if sys.argv[1]=='fit':
        m=learn(usable(problems));json.dump(dict(w=[round(float(v),6) for v in m['w']],b=round(float(m['b']),6),leak=float(m['leak'])),open(sys.argv[3],'w'))
    else:
        m=json.load(open(sys.argv[3]));m['w']=np.array(m['w']);print(json.dumps(evaluate(problems,m),indent=1))

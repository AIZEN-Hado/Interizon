"""Learn from facts a machine can check, then judge statements it cannot.

decay204.py TRAIN_DIR TEST_DIR   directories written by mine204.py
"""
import json
from multiprocessing import Pool
from pathlib import Path
import sys

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score,roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from engine204 import NAMES,Dictionary,rows,table
from mine204 import SPLIT

CAP=5000
SHAPE=[NAMES.index(n) for n in 'neutral ratio removed added size signature returns raises touches'.split()]
ALL=list(range(len(NAMES)))

def build(args):
    folder,repo,links=args
    data=rows(folder,repo,CAP)
    X,Y,_=table(data,links)
    meta=[(repo,t,r['same'],i,r['days']) for i,r in enumerate(data) for t,*_ in r['items']]
    return X,Y,meta

def load(folder,repos,links):
    with Pool(2) as pool:
        parts=pool.map(build,[(folder,r,links) for r in repos],chunksize=1)
    meta=[m for p in parts for m in p[2]]
    out=dict(X=np.vstack([p[0] for p in parts]),dead=np.concatenate([p[1] for p in parts]),
             repo=np.array([m[0] for m in meta]),fact=np.array([m[1]=='fact' for m in meta]),
             same=np.array([m[2] for m in meta]),change=np.array([f'{m[0]}:{m[3]}' for m in meta]),
             days=np.array([m[4] for m in meta],float))
    out['real']=~out['same']&(out['X'][:,0]==0)
    return out

def fit(d,mask,cols,kind):
    n={r:max((mask&(d['repo']==r)).sum(),1) for r in set(d['repo'])}
    w=np.array([n[r]**-.5 for r in d['repo'][mask]])
    w/=w.mean()
    X,y=d['X'][mask][:,cols],d['dead'][mask]
    if kind=='trees':
        m=HistGradientBoostingClassifier(max_iter=120,learning_rate=.05,max_leaf_nodes=8,min_samples_leaf=100,
                                         l2_regularization=10,random_state=0).fit(X,y,sample_weight=w)
    else:
        m=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=500))
        m.fit(X,y,logisticregression__sample_weight=w)
    return lambda d:m.predict_proba(d['X'][:,cols])[:,1]

def inside(d,p,mask):
    """Per change, share of (dead, surviving) statement pairs ranked correctly."""
    index=np.flatnonzero(mask)
    index=index[np.argsort(d['change'][index],kind='stable')]
    cuts=np.flatnonzero(d['change'][index][1:]!=d['change'][index][:-1])+1
    out=[]
    for g in np.split(index,cuts):
        a,b=p[g[d['dead'][g]]],p[g[~d['dead'][g]]]
        if len(a) and len(b):
            out.append((a[:,None]>b).mean()+.5*(a[:,None]==b).mean())
    return np.array(out)

def interval(values,seed=20401):
    rng=np.random.default_rng(seed)
    return [round(float(x),4) for x in (values.mean(),*np.quantile([values[rng.integers(0,len(values),len(values))].mean()
                                                                for _ in range(2000)],(.025,.975)))]

def measure(d,p,mask):
    y=d['dead']
    each={r:round(float(roc_auc_score(y[mask&(d['repo']==r)],p[mask&(d['repo']==r)])),4)
          for r in sorted(set(d['repo'])) if y[mask&(d['repo']==r)].sum()>=15}
    cut=np.sort(p[mask&y])[int(.2*(mask&y).sum())]
    return dict(auc=round(float(roc_auc_score(y[mask],p[mask])),4),ap=round(float(average_precision_score(y[mask],p[mask])),4),
                project_auc=round(float(np.mean(list(each.values()))),4),inside_change=interval(inside(d,p,mask)),
                inside_n=len(inside(d,p,mask)),good_flagged_to_catch_80=round(float((p[mask&~y]>=cut).mean()),4),by_project=each)

def scores(train,test):
    f,s=train['fact']&~train['same'],~train['fact']&~train['same']
    ratio=NAMES.index('ratio')
    return {'age':test['days'],'commits touching the file':test['X'][:,NAMES.index('touches')],
            'size of the edit':test['X'][:,ratio],
            'change shape, human labels':fit(train,s,SHAPE,'trees')(test),
            'engine, human labels':fit(train,s,ALL,'trees')(test),
            'engine, checkable facts only':fit(train,f,ALL,'trees')(test),
            'equation, checkable facts only':fit(train,f,ALL,'line')(test)}

def survival(d):
    out={}
    for name,mask in (('function unchanged',d['same']),('cosmetic change',~d['same']&~d['real']),('real change',d['real'])):
        for kind,k in (('facts',d['fact']),('statements',~d['fact'])):
            if (mask&k).sum():
                out[f'{name}, {kind}']=dict(n=int((mask&k).sum()),dead=round(float(d['dead'][mask&k].mean()),4))
    changes=~d['same']
    first=np.unique(d['change'][changes],return_index=True)[1]
    out['share of changes that are cosmetic']=round(float((~d['real'][changes])[first].mean()),4)
    return out

def run(train_dir,test_dir):
    links=Dictionary([r for n in SPLIT['train'] for r in rows(train_dir,n)])
    train,test=load(train_dir,SPLIT['train'],links),load(test_dir,SPLIT['test'],links)
    P=scores(train,test)
    S,F=~test['fact']&test['real'],test['fact']&test['real']
    out=dict(train_items=len(train['dead']),test_items=len(test['dead']),survival=survival(test),
             statements={k:measure(test,p,S) for k,p in P.items()},
             facts={k:measure(test,P[k],F) for k in ('size of the edit','engine, checkable facts only','equation, checkable facts only')})
    a,b=(inside(test,P[k],S) for k in ('equation, checkable facts only','engine, human labels'))
    out['inside-change: facts equation minus human-label engine']=interval(a-b)
    return out,P,test

if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:3])[0],indent=1))

"""Score the engine against the blind verdicts. score204.py TRAIN_DIR TEST_DIR KEY"""
import json,sys
import numpy as np
from sklearn.metrics import roc_auc_score
from decay204 import run

def main(train,test_dir,key):
    _,P,test=run(train,test_dir)
    key=json.load(open(key));v=json.load(open('judged204.json'))
    false=np.array([str(k['k']) in v['false'] for k in key]);clear=np.array([k['k'] not in v['unclear'] for k in key])
    dead=np.array([k['dead'] for k in key])
    first={}
    for i,c in enumerate(test['change']):
        first.setdefault(c,i)
    at=np.array([first[f"{k['repo']}:{k['row']}"]+k['item'] for k in key])
    assert (test['dead'][at]==dead).all() and not test['fact'][at].any() and test['real'][at].all()
    pool=test['real']&~test['fact']
    base=test['dead'][pool].mean()
    weight=np.where(dead,base/dead.mean(),(1-base)/(1-dead.mean()))
    rng=np.random.default_rng(20403);out={}
    f,d=false[clear],dead[clear]
    out['labelled dead: read as false / still true']=[int((f&d).sum()),int((~f&d).sum())]
    out['labelled alive: read as false / still true']=[int((f&~d).sum()),int((~f&~d).sum())]
    out['estimated share truly false after a real change']=round(float((false*weight)[clear].sum()/weight[clear].sum()),4)
    out['auc against the reading']={}
    for n,p in P.items():
        q=p[at][clear];b=[]
        for _ in range(2000):
            i=rng.integers(0,len(q),len(q))
            if 0<f[i].sum()<len(i): b.append(roc_auc_score(f[i],q[i]))
        out['auc against the reading'][n]=[round(float(x),3) for x in (roc_auc_score(f,q),*np.quantile(b,(.025,.975)))]
    return out

if __name__=='__main__':
    print(json.dumps(main(*sys.argv[1:4]),indent=1))

"""Second blind reading, larger, with the engine frozen in 204.

confirm205.py draw TEST_DIR TEXT KEY
confirm205.py score TRAIN_DIR TEST_DIR KEY
"""
import difflib,json,random,re,sys
import numpy as np
from sklearn.metrics import roc_auc_score
from decay204 import CAP,run
from engine204 import rows
from judge204 import sample
from mine204 import SPLIT

RULES=('size of the edit','change shape, human labels','engine, human labels',
       'engine, checkable facts only','equation, checkable facts only')

def readable(text):
    return len(text.split())>=4 and not re.search(r'```|>>>|\bExamples?\b|\bSee\b|::',text)

def draw(folder,n=130,seed=20501):
    """Reworded or removed sentences only: that is where falsehood was found."""
    used={(repo,item[2]) for _,repo,_,_,_,item in sample(folder)}
    pool=[]
    for repo in SPLIT['test']:
        for i,r in enumerate(rows(folder,repo,CAP)):
            if r['same'] or r['a']==r['b']:
                continue
            d=list(difflib.unified_diff(r['old'].splitlines(),r['new'].splitlines(),lineterm='',n=1))[2:]
            if len(d)>30:
                continue
            for j,(kind,_,text,alive) in enumerate(r['items']):
                if kind=='statement' and not alive and readable(text) and (repo,text) not in used:
                    used.add((repo,text))
                    pool.append((repo,i,j,text,d))
    picked=random.Random(seed).sample(pool,min(n,len(pool)))
    return picked,len(pool)

def score(train,test_dir,key,verdicts='judged205.json'):
    _,P,test=run(train,test_dir)
    key,v=json.load(open(key)),json.load(open(verdicts))
    first={}
    for i,c in enumerate(test['change']):
        first.setdefault(c,i)
    at=np.array([first[f"{k['repo']}:{k['row']}"]+k['item'] for k in key])
    assert test['dead'][at].all() and test['real'][at].all() and not test['fact'][at].any()
    clear=np.array([k['k'] not in v['unclear'] for k in key])
    f=np.array([str(k['k']) in v['false'] for k in key])[clear]
    Q={n:P[n][at][clear] for n in RULES}
    rng=np.random.default_rng(20502)
    picks=[i for i in (rng.integers(0,len(f),len(f)) for _ in range(4000)) if 0<f[i].sum()<len(i)]
    boot={n:np.array([roc_auc_score(f[i],q[i]) for i in picks]) for n,q in Q.items()}
    limits=lambda b:[round(float(x),3) for x in np.quantile(b,(.025,.975))]
    main='engine, checkable facts only'
    return dict(judged=int(clear.sum()),false=int(f.sum()),
        auc={n:[round(float(roc_auc_score(f,q)),3),*limits(boot[n])] for n,q in Q.items()},
        engine_minus={n:[round(float(roc_auc_score(f,Q[main])-roc_auc_score(f,q)),3),*limits(boot[main]-boot[n])]
                      for n,q in Q.items() if n!=main})

if __name__=='__main__':
    if sys.argv[1]=='draw':
        picked,size=draw(sys.argv[2])
        print('pool',size)
        with open(sys.argv[3],'w') as f:
            for k,(repo,i,j,text,d) in enumerate(picked):
                print(f"### {k} {repo}: {' '.join(text.split())[:400]}\n"+'\n'.join(x[:230] for x in d),file=f)
        json.dump([dict(k=k,repo=p[0],row=p[1],item=p[2]) for k,p in enumerate(picked)],open(sys.argv[4],'w'))
    else:
        print(json.dumps(score(*sys.argv[2:5]),indent=1))

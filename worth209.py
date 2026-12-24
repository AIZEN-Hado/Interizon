"""Experiment 209: which functions will later work need again?

worth209.py design HARVEST        compare rules and fit the model on the thirteen design projects
worth209.py test HARVEST          the seven sealed projects, once, after the freeze
HARVEST is written by mine209.py.
"""
import gzip
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

HERE=Path(__file__).parent
DESIGN='flask requests click jinja scrapy celery pytest networkx pandas django aiohttp rich sphinx'.split()
SEALED='werkzeug httpx black pydantic matplotlib scikit-learn sqlalchemy'.split()
ROOMS=(.05,.10,.25)
HORIZON=200         # a need: an edit of a known function within the next 200 commits
WARM=200            # commits before the first decision
BIG=50              # commits editing more functions than this are neither needs nor interest
HALVES=np.array((25,50,100,200,400,800,1600,3200),float)
FIX=re.compile(r'\b(fix(e[sd])?|bug|regress\w*|issue|crash|broken|wrong|incorrect)\b|#\d+',re.I)
ADD=re.compile(r'\b(add(s|ed)?|implement\w*|support|new|allow\w*|feature|introduce\w*)\b',re.I)
TIDY=re.compile(r'\b(typo|docs?|docstrings?|comments?|pep8|flake8|lint|style|format\w*|black|isort|whitespace|cleanup|clean|'
                r'annotations?|typing|type|mypy|pyupgrade|rename\w*|remove\w*|deprecat\w*|drop|refactor\w*|simplif\w*)\b',re.I)
STATE='first last n authors fix add tidy size size0 group lastgroup born gap short live file name time method private dunder'.split()
AT={n:i for i,n in enumerate(STATE)}
FEATURES=('age idle days n rate authors fix add tidy size grew group lastgroup born gap short method private dunder used functions '
          'filesize near').split()+[f'{k}{int(h)}' for k in ('own','file','dir') for h in HALVES]
IX={n:i for i,n in enumerate(FEATURES)}
FADED=[IX[f'{k}{int(h)}'] for k in ('own','file','dir') for h in HALVES]

class Rows:
    def __init__(self,width): self.a,self.n=np.zeros((1024,width)),0
    def add(self):
        if self.n==len(self.a): self.a=np.vstack([self.a,np.zeros_like(self.a)])
        self.n+=1
        return self.n-1

def bump(row,start,now,last):
    s=slice(start,start+len(HALVES));row[s]=row[s]*np.exp2(-(now-last)/HALVES)+1

def lines(path):
    with gzip.open(path,'rt') as f:
        for line in f: yield json.loads(line)

def replay(history,step=HORIZON,horizon=HORIZON,big=BIG):
    """[(commit, live items, features, later edits)], counts. Features at commit t are computed before commit t+1 is read."""
    K=len(HALVES)
    items,files,folders,used=Rows(len(STATE)+K),Rows(K+3),Rows(K+1),Rows(1)   # files: last, faded, lines, folder
    index,file_id,folder_id,name_id,author_id,who,pairs={}, {}, {}, {}, {}, [], {}
    log,shots=[],[]
    t=now=known=fresh=0

    def folder(path):
        d=path.rpartition('/')[0]
        if d not in folder_id: folder_id[d]=folders.add()
        return folder_id[d]

    def shot():
        x=items.a[np.flatnonzero(items.a[:items.n,AT['live']])];g=lambda k:x[:,AT[k]]
        live=np.flatnonzero(items.a[:items.n,AT['live']])
        f=files.a[g('file').astype(int)];d=folders.a[f[:,-1].astype(int)]
        fade=lambda a,last:a*np.exp2(-(t-last)[:,None]/HALVES)
        near=np.zeros(len(live))
        if pairs:
            e=np.array(list(pairs));w=np.fromiter(pairs.values(),float,len(pairs));a=items.a[:items.n]
            heat=a[:,len(STATE)+3]*np.exp2(-(t-a[:,AT['last']])/HALVES[3])*a[:,AT['live']]
            near=np.bincount(e[:,0],w*heat[e[:,1]],items.n)[live]/g('n')
        L=np.log1p;n=g('n');home=g('file').astype(int)
        return live,np.column_stack([
            L(t-g('first')),L(t-g('last')),L((now-g('time'))/86400),L(n),n/(t-g('first')+100)*100,L(g('authors')),g('fix')/n,g('add')/n,
            g('tidy')/n,L(g('size')),L(g('size'))-L(g('size0')),g('group')/n,g('lastgroup'),g('born'),L(g('gap')),g('short')/n,g('method'),
            g('private'),g('dunder'),L(used.a[g('name').astype(int),0].clip(0)),L(np.bincount(home,minlength=files.n)[home]),L(f[:,-2]),
            L(near),fade(x[:,len(STATE):],g('last')),fade(f[:,1:1+K],f[:,0]),fade(d[:,1:],d[:,0])]).astype('f4')

    for c in history:
        t+=1;now=max(now,c['time']);edited=c['edited']
        moves=[(b,index.pop(a,{}),file_id.pop(a,None)) for a,b in c['moved']]
        for path,held,f in moves:
            for i in index.get(path,{}).values(): items.a[i,AT['live']]=0
            index[path]=held
            if f is not None: file_id[path]=f;files.a[f,-1]=folder(path)
        for path,size in c['sizes'].items():
            if path in file_id: files.a[file_id[path],-2]=size
        for w,k in c['spread'].items():
            if w not in name_id: name_id[w]=used.add()
            used.a[name_id[w],0]+=k
        for g in c['gone']:
            path,name=g.split('::');i=index.get(path,{}).get(name)
            if i is not None: items.a[i,AT['live']]=0
        for k,(size,_) in edited.items():
            path,name=k.split('::');i=index.get(path,{}).get(name)
            if i is not None: items.a[i,AT['size']]=size
        if 0<len(edited)<=big:
            title=c['text'].split('\n')[0];kind=[bool(r.search(title)) for r in (FIX,ADD,TIDY)]
            author=author_id.setdefault(c['author'],len(author_id));group=np.log(len(edited));here=[]
            for k,(size,born) in edited.items():
                path,name=k.split('::');short=name.rpartition('.')[2]
                if path not in file_id: file_id[path]=files.add();files.a[file_id[path],-1]=folder(path)
                files.a[file_id[path],-2]=c['sizes'].get(path,files.a[file_id[path],-2])
                i=index.setdefault(path,{}).get(name)
                if i is None:
                    fresh+=1;index[path][name]=i=items.add();who.append(set());x=items.a[i]
                    if short not in name_id: name_id[short]=used.add()
                    for key,v in dict(first=t,last=t,born=born,gap=5000,size=size,size0=size,name=name_id[short],method='.' in name,
                                      private=short[0]=='_' and short[:2]!='__',dunder=short[:2]=='__').items(): x[AT[key]]=v
                else:
                    known+=1;log.append((t,i));x=items.a[i];gap=t-x[AT['last']];x[AT['gap']]=gap;x[AT['short']]+=gap<=20
                bump(x,len(STATE),t,x[AT['last']]);who[i].add(author)
                for key,v in dict(last=t,live=1,time=now,file=file_id[path],authors=len(who[i]),lastgroup=group).items(): x[AT[key]]=v
                for key,v in zip(('n','fix','add','tidy','group'),(1,*kind,group)): x[AT[key]]+=v
                here.append(i)
            touched=sorted({file_id[k.split('::')[0]] for k in edited})
            for f in touched: bump(files.a[f],1,t,files.a[f,0]);files.a[f,0]=t
            for d in sorted({int(files.a[f,-1]) for f in touched}): bump(folders.a[d],1,t,folders.a[d,0]);folders.a[d,0]=t
            if len(here)<=20:
                for i in here:
                    for j in here:
                        if i!=j: pairs[i,j]=pairs.get((i,j),0)+1
        if t>=WARM and t%step==0: shots.append((t,*shot()))
    log=np.array(log or [(0,0)])                 # labels: only here is the future looked at
    out=[]
    for at,live,X in shots:
        if at+horizon<=t:
            a,b=np.searchsorted(log[:,0],[at+1,at+horizon+1])
            out.append((at,live,X,np.bincount(log[a:b,1],minlength=items.n)[live]))
    return out,dict(commits=t,functions=items.n,later_edits_of_known=round(known/max(known+fresh,1),3))

# ---- rules: each takes (features, commit) and returns a score per item

def column(name): return lambda X,t:X[:,IX[name]].astype(float)
def line(X): return X[:,IX['size']].astype(float)
def fading(h): return lambda X,t:np.log(X[:,IX[f'own{h}']].astype(float)+1e-9)
def by_size(X,t): return fading(400)(X,t)+line(X)
def busy(X): return .3*np.log(X[:,IX['file100']].astype(float)+.02)
def shipped(X,t): return by_size(X,t)+busy(X)

SIMPLE={'by chance':lambda X,t:np.random.default_rng(t).random(len(X)),
        'most recent':lambda X,t:-column('idle')(X,t),
        'most edits':lambda X,t:column('n')(X,t)-1e-3*column('idle')(X,t),
        'busiest file':column('file100'),'most widely named':column('used'),'longest':column('size'),
        'fading edits':fading(400),'fading edits x lines':by_size,'fading edits x lines x busy file':shipped}
BY_LINE={'by chance':SIMPLE['by chance'],                                # when a note costs as much room as the function has lines
         'most edits':lambda X,t:column('n')(X,t)-line(X),'fading edits':lambda X,t:fading(400)(X,t)-line(X),
         'fading edits x busy file':lambda X,t:fading(400)(X,t)+busy(X)-line(X)}
BEST='fading edits x lines x busy file'

def ready(X):
    X=X.astype(float);X[:,FADED]=np.log(X[:,FADED]+.02);return X

def sample(shots,seed,cap=40000):
    X=np.vstack([s[2] for s in shots]);y=np.concatenate([s[3] for s in shots]);rng=np.random.default_rng(seed)
    if len(y)>cap: i=np.sort(rng.choice(len(y),cap,replace=False));X,y=X[i],y[i]
    return X,y

def fit(samples):
    """Poisson regression on the number of later edits. Projects weigh by the square root of their size."""
    from sklearn.linear_model import PoissonRegressor
    X=ready(np.vstack([s[0] for s in samples]));y=np.minimum(np.concatenate([s[1] for s in samples]),20)
    w=np.concatenate([np.full(len(s[1]),len(s[1])**-.5) for s in samples])
    mean,std=X.mean(0),X.std(0)+1e-9
    m=PoissonRegressor(alpha=.01,max_iter=500).fit((X-mean)/std,y,sample_weight=w/w.mean())
    return dict(features=FEATURES,weights=[float(f'{v:.6g}') for v in m.coef_/std])

def learned(model):
    w=np.array(model['weights']);return lambda X,t:ready(X)@w

# ---- measures

def top(s,live,k): return np.lexsort((live,-s))[:k]

def measure(shots,rules,rooms=ROOMS):
    """Share of later needs met. all: free choice each time. once: what was dropped cannot return until edited again.
    each: every function needed counts once however often it was edited."""
    need=sum(int(s[3].sum()) for s in shots);once=sum(int((s[3]>0).sum()) for s in shots);out={}
    for name,rule in rules.items():
        got={k:np.zeros(len(rooms)) for k in ('all','each','evict')};held=[None]*len(rooms)
        for t,live,X,y in shots:
            s=rule(X,t);order=top(s,live,len(live))
            recent=np.expm1(X[:,IX['idle']])<HORIZON-.5
            for j,r in enumerate(rooms):
                k=math.ceil(r*len(live));pick=order[:k]
                got['all'][j]+=y[pick].sum();got['each'][j]+=(y[pick]>0).sum()
                can=np.arange(len(live)) if held[j] is None else np.flatnonzero(recent|np.isin(live,held[j]))
                pick=can[top(s[can],live[can],k)];held[j]=live[pick];got['evict'][j]+=y[pick].sum()
        out[name]={k:(v/max(once if k=='each' else need,1)).round(4).tolist() for k,v in got.items()}
    best=np.zeros(len(rooms))
    for t,live,X,y in shots:
        s=np.sort(y)[::-1];best+=[s[:math.ceil(r*len(live))].sum() for r in rooms]
    out['perfect foresight']=dict(all=(best/max(need,1)).round(4).tolist())
    return out

def by_line(shots,rules,rooms=ROOMS):
    """Share of later needs met when room is a share of all lines, taking the best score per line first."""
    out={k:np.zeros(len(rooms)) for k in rules};need=sum(int(s[3].sum()) for s in shots)
    for t,live,X,y in shots:
        size=np.expm1(line(X))
        for name,rule in rules.items():
            order=top(rule(X,t),live,len(live));used=np.cumsum(size[order])
            out[name]+=[y[order[used<=r*size.sum()]].sum() for r in rooms]
    return {k:dict(all=(v/max(need,1)).round(4).tolist()) for k,v in out.items()}

def interval(v,seed=20901,n=10000):
    v=np.array(v);rng=np.random.default_rng(seed);b=v[rng.integers(0,len(v),(n,len(v)))].mean(1)
    return [round(float(x),4) for x in (v.mean(),*np.quantile(b,(.025,.975)))]

PAIRS=[('learned',BEST),('learned','fading edits x lines'),('learned','fading edits'),(BEST,'fading edits x lines'),
       ('fading edits x lines','fading edits'),(BEST,'fading edits'),(BEST,'most recent'),(BEST,'most edits'),(BEST,'longest'),
       ('longest','fading edits')]
VARIANTS={'next 50':dict(horizon=50),'next 1000':dict(horizon=1000),'mass edits counted':dict(big=10**9)}
LINE_PAIRS=[('learned','fading edits x busy file'),('fading edits x busy file','fading edits')]

def summary(by,pairs):
    names=list(by);rules=list(by[names[0]]);kinds=[k for k in ('all','each','evict') if k in by[names[0]][rules[0]]]
    pick=lambda rule,kind,j:[by[p][rule][kind][j] for p in names];out={}
    for rule in rules:
        out[rule]={k:[interval(pick(rule,k,j)) for j in range(len(ROOMS))] for k in by[names[0]][rule]}
    def gap(a,b,kind='all'):
        d=[np.subtract(pick(a,kind,j),pick(b,kind,j)) for j in range(len(ROOMS))]
        return [dict(lead=interval(v),wins=int((v>0).sum())) for v in d]
    return dict(projects=names,rules=out,leads={f'{a} - {b}':{k:gap(a,b,k) for k in kinds} for a,b in pairs})

def no_future(path,cut):
    """Replay only the first `cut` commits: every feature must be identical to the full replay's."""
    from itertools import islice
    whole=[s for s in replay(lines(path),horizon=0)[0] if s[0]<=cut];part=replay(islice(lines(path),cut),horizon=0)[0]
    return len(whole)==len(part)>0 and all(a[0]==b[0] and np.array_equal(a[1],b[1]) and np.array_equal(a[2],b[2]) for a,b in zip(whole,part))

def score(folder,p,model):
    path=folder/f'{p}.jsonl.gz';ours=learned(model);shots,_=replay(lines(path))
    few={k:SIMPLE[k] for k in ('most recent','fading edits',BEST)}|{'learned':ours}
    out=dict(items=measure(shots,{**SIMPLE,'learned':ours}),lines=by_line(shots,{**BY_LINE,'learned':lambda X,t:ours(X,t)-line(X)}))
    for k,change in VARIANTS.items(): out[k]={r:dict(all=v['all']) for r,v in measure(replay(lines(path),**change)[0],few).items()}
    print(p,out['items'][BEST]['all'],out['items']['learned']['all'],flush=True)
    return out

def report(counts,by):
    part=lambda k:{p:v[k] for p,v in by.items() if any(v[k][BEST if k!='lines' else 'learned']['all'])}   # too short a history has no needs to count
    return dict(counts=counts,by_project=by,items=summary(part('items'),PAIRS),lines=summary(part('lines'),LINE_PAIRS),
                **{k:summary(part(k),PAIRS[:1]+[(BEST,'fading edits'),(BEST,'most recent')]) for k in VARIANTS})

def count(path):
    n=replay(lines(path))[1];n['no_future']=no_future(path,n['commits']//2//HORIZON*HORIZON);return n

def design(folder):
    counts={p:count(folder/f'{p}.jsonl.gz') for p in DESIGN}
    samples={p:sample(replay(lines(folder/f'{p}.jsonl.gz'))[0],i) for i,p in enumerate(DESIGN)}
    (HERE/'model209.json').write_text(json.dumps(fit(list(samples.values())),indent=1)+'\n')
    # each design project is scored by a model that never saw it
    return report(counts,{p:score(folder,p,fit([samples[q] for q in DESIGN if q!=p])) for p in DESIGN})

def test(folder):
    model=json.loads((HERE/'model209.json').read_text())
    return report({p:count(folder/f'{p}.jsonl.gz') for p in SEALED},{p:score(folder,p,model) for p in SEALED})

if __name__=='__main__':
    mode,folder=sys.argv[1],Path(sys.argv[2])
    result={'design':design,'test':test}[mode](folder)
    (HERE/{'design':'design209.json','test':'worth209.json'}[mode]).write_text(json.dumps(result,indent=1)+'\n')
    for part in ('items','lines',*VARIANTS):
        print(f'== {part}')
        for rule,v in result[part]['rules'].items(): print(f'{rule:34s}',*(f"{k} {' '.join(f'{x[0]:.3f}' for x in c)}" for k,c in v.items()))
        for k,v in result[part]['leads'].items(): print(k,*(f"{kind} {[(*x['lead'],x['wins']) for x in c]}" for kind,c in v.items()),sep='\n   ')

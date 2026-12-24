"""Experiment 210: does the memory fetch the functions a real past task went on to edit, within a token budget?

find210.py fit  DATA    train on the 13 design projects, check with each project held out; writes find.json, design210.json
find210.py check DATA   rebuild the memory from the parent alone for some design tasks; answers must be identical
find210.py test DATA    score the 7 sealed projects with the frozen weights; writes result210.json
DATA holds NAME.pkl made by mine210.py. The query is the commit message only.
"""
import json,pickle,re,sys
from pathlib import Path
import numpy as np
from find import FEATURES,Memory,Post,bare,bm25,norm,pack,words
HERE=Path(__file__).parent
DESIGN='flask requests click jinja scrapy celery pytest networkx pandas django aiohttp rich sphinx'.split()
SEALED='werkzeug httpx black pydantic matplotlib scikit-learn sqlalchemy'.split()
BUDGETS=(2000,8000,32000);POWERS=(0,.25,.5,.75,1);L2=1e-3
SINGLE=('recent often body name path past_tasks all_text').split()      # one kind of evidence each
TEXT=[f in('name','path','text','text_rank','said_name','said_path') for f in FEATURES]

def load(data,name):
    d=pickle.load(open(Path(data)/f'{name}.pkl','rb'));m=Memory(model=None);m.body=Post();N=len(d['commits'])
    for p,q,s in d['functions']: m.add_function(p,q,s);m.body.add(words(s))
    for msg,touched in reversed(d['commits']): m.add_commit(msg,touched)
    return d,m,[(t,m.view(t['live'],[N-1-c for c in t['past']])) for t in d['tasks']]
def leaks(task,functions):
    """Does the message contain a needed function's name or file stem, in any case, even inside a longer word?"""
    text=task['text'].lower();ws=set(re.findall(r'\w+',text))
    for r in task['need']:
        p,q,_=functions[r];s=p[:-3].split('/');s=(s[-2] if s[-1]=='__init__' and len(s)>1 else s[-1]).lower();n=bare(q).lower()
        if n in ws or s in ws: return True
        if any(len(x)>=4 and x in text for x in(n.strip('_'),s.strip('_'))): return True
    return False
def prepare(data,name):
    """Evidence, single-method scores and the answer for each task of one project."""
    d,m,views=load(data,name);out=[]
    for t,v in views:
        q=words(t['text']);X=v.features(t['text']);n=v.n
        single=dict(recent=v.recent,often=v.often,body=bm25(m.body,v.pos,n,q),name=bm25(m.name,v.pos,n,q,b=.3),path=bm25(m.path,v.pos,n,q,b=.3),
                    past_tasks=X[:,FEATURES.index('past_tasks')],all_text=bm25(m.text,v.pos,n,q))
        out.append(dict(X=X,single=single,cost=v.cost,file=v.file,need=np.searchsorted(t['live'],t['need']),leak=leaks(t,d['functions'])))
    return out
def share(t,score,budget,power):
    got=pack(score,t['cost'],budget,power);assert t['cost'][got].sum()<=budget
    got=set(got);need={int(t['file'][i]) for i in t['need']}
    return np.mean([i in got for i in t['need']]),len(need&{int(t['file'][i]) for i in got})/len(need)
def soft(X,w): s=X@w;s=np.exp(s-s.max());return s/s.sum()

def train(P,names,use,keep=300):
    """One softmax over each task's functions, so the needed ones should outweigh the rest. Projects weigh the same."""
    from scipy.optimize import minimize
    use=np.flatnonzero(use);Xs,start,Y,W=[],[0],[],[];key=[FEATURES.index(f) for f in('text','past_tasks')]
    for n in names:
        for t in P[n]:
            X,need=t['X'],t['need']
            if len(X)>keep: k=np.union1d(np.argsort(-X[:,key].sum(1),kind='stable')[:keep],need);X=X[k];need=np.searchsorted(k,need)
            Xs.append(X[:,use]);Y.append(start[-1]+need);start.append(start[-1]+len(X));W.append(1/len(P[n]))
    X=np.concatenate(Xs);st=np.array(start[:-1]);seg=np.repeat(np.arange(len(st)),np.diff(start));W=np.array(W)/sum(W)
    sd=X.std(0)+1e-9;X=(X-X.mean(0))/sd;goal=sum(w*X[y].mean(0) for y,w in zip(Y,W))
    def loss(b):
        s=X@b;mx=np.maximum.reduceat(s,st);e=np.exp(s-mx[seg]);z=np.add.reduceat(e,st)
        return (W*(np.log(z)+mx)).sum()-b@goal+L2*b@b,X.T@(e/z[seg]*W[seg])-goal+2*L2*b
    out=np.zeros(len(FEATURES));out[use]=minimize(loss,np.zeros(len(use)),jac=True,method='L-BFGS-B',options=dict(maxiter=150)).x/sd;return out

def score_all(P,methods,budget):
    """methods: name -> (function(project,task)->score, power). Per project: functions and files, all tasks and unnamed tasks."""
    out={}
    for l,(f,power) in methods.items():
        out[l]={}
        for n,ts in P.items():
            r=np.array([share(t,f(n,t),budget,power) for t in ts]);u=np.array([not t['leak'] for t in ts])
            out[l][n]=dict(all=float(r[:,0].mean()),files=float(r[:,1].mean()),unnamed=float(r[u,0].mean()) if u.any() else None,unnamed_files=float(r[u,1].mean()) if u.any() else None)
    return out
def interval(x):
    x=np.asarray(x,float);b=np.random.default_rng(210).integers(len(x),size=(20000,len(x)));m=x[b].mean(1)
    return [round(float(v),3) for v in(x.mean(),*np.quantile(m,[.025,.975]))]
def column(R,l,k,names): return [R[l][n][k] for n in names if R[l][n][k] is not None]
def report(R,names,against):
    for k in('all','unnamed','files','unnamed_files'):
        print(f'  {k}')
        for l in R: print(f'    {l:22}',*(f'{v:.3f}' for v in interval(column(R,l,k,names))),end='' if l!='memory' else '')or print('' if l==against else '   minus '+against+': %.3f [%.3f, %.3f]'%tuple(interval(np.subtract(column(R,l,k,names),column(R,against,k,names)))))
def methods(w,text,powers):
    """w(project), text(project) -> weights. Every single method is given its own best power on design."""
    M={l:(lambda n,t,l=l:t['single'][l]+1e-12,powers[l]) for l in SINGLE}
    M['weighted_text']=(lambda n,t:t['X'][:,FEATURES.index('text')]+1e-12,powers['weighted_text'])
    M['text_only_trained']=(lambda n,t:soft(t['X'],text(n)),powers['text_only_trained']);M['memory']=(lambda n,t:soft(t['X'],w(n)),powers['memory'])
    return M

def fit(data):
    P={n:prepare(data,n) for n in DESIGN};print({n:(len(P[n]),sum(not t['leak'] for t in P[n])) for n in DESIGN},flush=True)
    every=np.ones(len(FEATURES),bool)
    held={n:train(P,[x for x in DESIGN if x!=n],every) for n in DESIGN};heldt={n:train(P,[x for x in DESIGN if x!=n],np.array(TEXT)) for n in DESIGN}
    zero=dict.fromkeys(SINGLE+['weighted_text','text_only_trained','memory'],0);table={}
    for p in POWERS:
        R=score_all(P,methods(held.get,heldt.get,dict.fromkeys(zero,p)),8000);table[p]={l:np.mean(column(R,l,'all',DESIGN)) for l in R}
    powers={l:max(POWERS,key=lambda p:(round(table[p][l],6),-p)) for l in zero};print('powers',powers)
    M=methods(held.get,heldt.get,powers);design={b:score_all(P,M,b) for b in BUDGETS}
    for b in BUDGETS: print('budget',b);report(design[b],DESIGN,'all_text')
    for f in('past tasks',['past_tasks','past_files']),('edit history',['recent','often','file_recent','file_often','never']),('names said',['said_name','said_path']):
        use=np.array([x not in f[1] for x in FEATURES]);h={n:train(P,[x for x in DESIGN if x!=n],use) for n in DESIGN}
        R=score_all(P,{'x':(lambda n,t:soft(t['X'],h[n]),powers['memory'])},8000);print('without',f[0],*(round(np.mean(column(R,'x',k,DESIGN)),3) for k in('all','unnamed')))
    w,text=train(P,DESIGN,every),train(P,DESIGN,np.array(TEXT))
    json.dump(dict(features=FEATURES,weights=[round(float(x),4) for x in w],power=powers['memory'],text_only=[round(float(x),4) for x in text],powers=powers),open(HERE/'find.json','w'),indent=1)
    json.dump(design,open(HERE/'design210.json','w'),indent=1,sort_keys=True);print(dict(zip(FEATURES,w.round(2))))
def test(data):
    d=json.load(open(HERE/'find.json'));w,text=np.array(d['weights']),np.array(d['text_only'])
    P={n:prepare(data,n) for n in SEALED};counts={n:[len(P[n]),sum(not t['leak'] for t in P[n])] for n in SEALED};print(counts)
    R={b:score_all(P,methods(lambda n:w,lambda n:text,d['powers']),b) for b in BUDGETS}
    for b in BUDGETS: print('budget',b);report(R[b],SEALED,'all_text')
    json.dump(dict(tasks=counts,shares=R),open(HERE/'result210.json','w'),indent=1,sort_keys=True)
    for n in SEALED: print(n,{l:round(R[8000][l][n]['all'],3) for l in('all_text','weighted_text','text_only_trained','memory')})
def check(data):
    w=np.array(json.load(open(HERE/'find.json'))['weights']);k=0
    for n in('flask','requests','scrapy','pytest'):
        d,m,views=load(data,n);N=len(d['commits'])
        for t,v in views[::16]:
            alone=Memory(model=None)
            for r in t['live']: alone.add_function(*d['functions'][r])
            for c in reversed(t['past']): alone.add_commit(*d['commits'][c])
            assert np.array_equal(alone.view().score(t['text'],w),v.score(t['text'],w)),(n,t['sha']);k+=1
    print(k,'tasks: a memory built from the parent alone gives exactly the same scores')
if __name__=='__main__': dict(fit=fit,test=test,check=check)[sys.argv[1]](sys.argv[2])

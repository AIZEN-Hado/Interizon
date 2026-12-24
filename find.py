"""Find: bring back the few pieces of code a task needs, within a token budget. numpy only, no language model.

    m=Memory()
    m.add_function(path,name,source)          # semantic tier: code as it is now; adding it again supersedes the old version
    m.add_commit(message,[(path,name),...])   # episodic tier: a past task and the functions it touched; add oldest first
    for x in m.find('Fix the retry delay on redirects',budget_tokens=8000):
        print(x.path,x.name,x.tokens,x.why)   # working tier: what fits in the context window, and the reason for each

Evidence: words shared with the code, names mentioned outright, similar past tasks and what they touched, and
how recently and often the code was edited. A fixed weighted sum (find.json, trained by find210.py) turns it into
a score, and the budget goes to the best score per square root of token.
"""
import json
import math
import re
from collections import Counter,defaultdict
from pathlib import Path
from typing import NamedTuple
import numpy as np

STOP=frozenset('the a an of to is in for and or if it this that be as by with on are from not will can which when at was were has have its into than then only also other see we i so but do does no now use used using should would instead make more some all any there they them their e g ie eg self none true false return def'.split())
WORD=re.compile(r'[A-Za-z]+|\d+')
CAMEL=re.compile(r'([a-z0-9])([A-Z])|([A-Z]+)([A-Z][a-z])')
IDENT=re.compile(r'[A-Za-z_]\w*')
TOKEN=re.compile(r'[A-Za-z_][A-Za-z_0-9]*|\d+')
FEATURES=('name path text text_rank said_name said_path past_tasks past_files recent often file_recent file_often never').split()

def stem(w):
    for e in('ing','ed','es','s'):
        if w.endswith(e) and len(w)-len(e)>=4: return w[:-len(e)]
    return w
_split={}
def split(ident):
    """One identifier or word to lower-case stems: getRetryDelays -> get retry delay."""
    r=_split.get(ident)
    if r is None:
        spaced=CAMEL.sub(lambda m:f'{m[1] or m[3]} {m[2] or m[4]}',ident)
        r=tuple(w for w in(stem(x.lower()) for x in WORD.findall(spaced)) if w not in STOP and(len(w)>1 or w.isdigit()))
        if len(_split)<500000: _split[ident]=r
    return r
def words(text): return [w for t in TOKEN.findall(text) for w in split(t)]
def tokens(source): return math.ceil(len(source)/4)
def norm(path): return path[4:] if path.startswith('src/') else path
def bare(name): return name.split('#')[0].rsplit('.',1)[-1]
def top(x): return x/x.max() if len(x) and x.max()>0 else x

class Post:
    """Word -> which documents have it and how often."""
    def __init__(self): self.raw=defaultdict(list);self.done={};self.size=[]
    def add(self,ws):
        i=len(self.size);self.size.append(len(ws))
        for w,c in Counter(ws).items(): self.raw[w].append((i,c))
    def get(self,w):
        r=self.raw.get(w)
        if r is None: return None
        d=self.done.get(w)
        if d is None or d[0]!=len(r):
            a=np.array(r,dtype=np.int64);d=self.done[w]=(len(r),a[:,0],a[:,1].astype(float))
        return d[1],d[2]
def bm25(post,pos,n,query,k=1.2,b=.75,weight=None):
    """Okapi BM25 over the documents a view may see. pos maps document -> place in the view, or -1."""
    s=np.zeros(n)
    if not n: return s
    size=np.array(post.size,float);mean=size[pos[:len(size)]>=0].mean() or 1.
    for w in sorted(set(query)):
        p=post.get(w)
        if p is None: continue
        d,tf=p;q=pos[d];ok=q>=0
        if not ok.any(): continue
        d,tf,q=d[ok],tf[ok],q[ok];idf=math.log(1+(n-len(d)+.5)/(len(d)+.5))
        s[q]+=(weight[w] if weight else 1.)*idf*tf*(k+1)/(tf+k*(1-b+b*size[d]/mean))
    return s

def pack(score,cost,budget,power=.5):
    """Best score per token^power first; skip what no longer fits. The budget is never exceeded."""
    s=score/np.maximum(cost,1)**power;out=[];left=budget
    for i in np.lexsort((np.arange(len(s)),-s)):
        if s[i]<=0 or left<=0: break
        if cost[i]<=left: out.append(int(i));left-=cost[i]
    return out

class Item(NamedTuple):
    path:str
    name:str
    source:str
    tokens:int
    score:float      # share of the total score; ranks candidates, not a calibrated probability
    why:str

class View:
    """What the memory may see at one moment: some function versions and some commits, newest commit first.

    Nothing outside the view changes its answers, so a memory that already holds later code and later
    commits can be asked what it would have fetched earlier. Add nothing between making and using a view.
    """
    def __init__(self,m,rows,past):
        self.m=m;self.rows=np.asarray(rows,dtype=np.int64);self.past=np.asarray(past,dtype=np.int64);n=self.n=len(self.rows)
        self.pos=np.full(len(m.rows)+1,-1,dtype=np.int64);self.pos[self.rows]=np.arange(n)                 # row -> place
        self.age=np.full(len(m.commits)+1,-1,dtype=np.int64);self.age[self.past]=np.arange(len(self.past)) # commit -> how many commits ago
        self.cost=m.cost[self.rows];self.key=m.key_of[self.rows];self.named=np.bincount(m.bare_of[self.rows],minlength=len(m.bares)+1)
        self.fids,self.file=np.unique(m.file_of[self.key],return_inverse=True)
        self.at=np.full(len(m.keys)+1,-1,dtype=np.int64);self.at[self.key]=np.arange(n)
        self.fat=np.full(len(m.files)+1,-1,dtype=np.int64);self.fat[self.fids]=np.arange(len(self.fids))
        seen=[(c,m.touched[c]) for c in self.past if 0<len(m.touched[c])<=m.MASS]
        key=np.concatenate([t for _,t in seen]) if seen else np.zeros(0,int);many=np.array([len(t) for _,t in seen],dtype=np.int64)
        fade=np.exp(-self.age[np.repeat(np.array([c for c,_ in seen],dtype=np.int64),many)]/100);share=1/np.repeat(many,many)
        k=self.at[key];a=k>=0;f=self.fat[m.file_of[key]];b=f>=0;F=len(self.fids)
        self.recent=np.bincount(k[a],fade[a],minlength=n);self.often=np.bincount(k[a],minlength=n)
        self.file_recent=np.bincount(f[b],(fade*share)[b],minlength=F);self.file_often=np.bincount(f[b],share[b],minlength=F)
    def weigh(self,text,query):
        """Words most past tasks use (fix, add, change) say little; words of the first line say more."""
        L=len(self.past);title=set(words(text.strip().split('\n')[0]));w={}
        for x in set(query):
            p=self.m.msg.get(x);d=int((self.age[p[0]]>=0).sum()) if p is not None else 0
            w[x]=(min(1.,math.log((L+1)/(d+1))/5) if L>50 else 1.)*(1. if x in title else .5)
        return w
    def similar(self,query):
        """Similarity of each past commit's message to the task, by age, and the best forty."""
        L=len(self.past);sim=bm25(self.m.msg,self.age,L,query,b=.5)
        return sim,[a for a in np.lexsort((np.arange(L),-sim))[:40] if sim[a]>0 and 0<len(self.m.touched[self.past[a]])<=self.m.MASS]
    def features(self,text):
        """One row of evidence per function in the view; columns are FEATURES."""
        m,n=self.m,self.n
        if not n: return np.zeros((0,len(FEATURES)))
        q=words(text);weight=self.weigh(text,q)
        code=bm25(m.text,self.pos,n,q,weight=weight)
        said=set(IDENT.findall(text));low={x.lower() for x in said}
        looks={x for x in said if '_' in x or re.search(r'[a-z][A-Z]',x)}                                  # snake_case, camelCase
        looks|={x for t in re.findall(r'`+([^`]+)`+|([\w.]+)\(',text) for y in t for x in IDENT.findall(y)} # `quoted`, called(
        looks|={y for x in re.findall(r'\w+(?:\.\w+)+',text) for y in x.split('.')}                        # dotted.names
        name=np.zeros(n)
        for x in sorted(said):
            b=m.bares.get(x)
            if b is None or not self.named[b]: continue
            p=self.pos[np.array(m.defs[b])];p=p[p>=0];name[p]=(1. if x in looks else .3)/math.sqrt(len(p))
        slashed=text.replace('\\','/')
        path=np.array([1. if m.paths[f] in slashed else .5 if m.stems[f] in low else 0. for f in self.fids])
        votes,fvotes=np.zeros(n),np.zeros(len(self.fids));sim,best=self.similar(q)
        for a in best:
            t=m.touched[self.past[a]];s=sim[a]**2
            p=self.at[t];votes[p[p>=0]]+=s/math.sqrt(len(t))
            f=self.fat[np.unique(m.file_of[t])];f=f[f>=0];fvotes[f]+=s/math.sqrt(max(1,len(f)))
        return np.column_stack([top(bm25(m.name,self.pos,n,q,b=.3,weight=weight)),top(bm25(m.path,self.pos,n,q,b=.3)),top(code),
            -np.log1p(np.searchsorted(np.unique(-code),-code))/10,name,path[self.file],np.sqrt(top(votes)),np.sqrt(top(fvotes))[self.file],
            np.minimum(self.recent,3)/3,np.log1p(self.often)/3,np.minimum(self.file_recent,3)[self.file]/3,np.log1p(self.file_often)[self.file]/3,
            (self.often==0).astype(float)])
    def score(self,text,weights):
        s=self.features(text)@weights
        if not len(s): return s
        s=np.exp(s-s.max());return s/s.sum()
    def find(self,text,budget_tokens=8000,weights=None,power=None):
        """The items worth reading for this task, best first, their source together within budget_tokens."""
        model=self.m.model;s=self.score(text,model['weights'] if weights is None else weights);r=self.m.rows
        return [Item(*r[self.rows[i]],int(self.cost[i]),float(s[i]),self.why(text,i)) for i in pack(s,self.cost,budget_tokens,model['power'] if power is None else power)]
    def why(self,text,i):
        """The evidence for one item, in words."""
        m=self.m;r=self.rows[i];q=words(text);weight=self.weigh(text,q);out=[];path,name,_=m.rows[r];hit=[]
        if bare(name) in IDENT.findall(text): out.append('named in the task')
        if norm(path) in text: out.append('its file is named in the task')
        for w in sorted(set(q)):
            d,_=m.text.get(w) or (np.zeros(0,int),0)
            if r in d: hit.append((-weight[w]*math.log(1+self.n/(1+(self.pos[d]>=0).sum())),w))
        if hit: out.append('shares '+', '.join(w for _,w in sorted(hit)[:4]))
        a=next((a for a in self.similar(q)[1] if self.key[i] in m.touched[self.past[a]]),None)
        if a is not None: out.append(f'edited in a similar past task: "{m.commits[self.past[a]]}"')
        if self.often[i]: out.append(f'edited {self.often[i]} times, last {min(self.age[c] for c in m.by_key[self.key[i]] if self.age[c]>=0 and len(m.touched[c])<=m.MASS)+1} commits ago')
        elif self.file_often[self.file[i]]: out.append('its file was edited before')
        return '; '.join(out) or 'nothing better was left'

class Memory:
    MASS=50     # a commit that touched more functions than this says little about any one of them
    def __init__(self,model=Path(__file__).with_name('find.json')):
        self.rows=[];self.commits=[];self.touched=[]                   # function versions; first lines of commits; keys each touched
        self.text,self.name,self.path,self.msg=Post(),Post(),Post(),Post()
        self.keys={};self.files={};self.paths=[];self.stems=[];self.bares={};self.defs=defaultdict(list);self.by_key=defaultdict(list)
        self.current={};self._file,self._key,self._bare,self._cost=[],[],[],[];self._sealed=None
        self.model=None
        if model and Path(model).exists():
            d=json.loads(Path(model).read_text());assert d['features']==FEATURES
            self.model=dict(weights=np.array(d['weights']),power=d['power'])
    def _k(self,path,name):
        path=norm(path);k=self.keys.get((path,name))
        if k is None:
            k=self.keys[path,name]=len(self.keys);f=self.files.get(path)
            if f is None:
                f=self.files[path]=len(self.files);self.paths.append(path);q=re.sub(r'\.py$','',path).split('/')
                self.stems.append((q[-2] if q[-1]=='__init__' and len(q)>1 else q[-1]).lower())
            self._file.append(f)
        return k
    def add_function(self,path,name,source):
        """Remember a function as it is now. The older version is kept but is no longer current."""
        r=len(self.rows);k=self._k(path,name);self.rows.append((path,name,source));self._cost.append(tokens(source))
        p,w=words(re.sub(r'\.py$','',norm(path))),words(name.split('#')[0])
        self.text.add(p+w+words(source));self.name.add(w);self.path.add(p)
        b=self.bares.setdefault(bare(name),len(self.bares));self.defs[b].append(r);self._bare.append(b);self._key.append(k);self.current[k]=r;self._sealed=None
        return r
    def remove_function(self,path,name):
        self.current.pop(self.keys.get((norm(path),name)),None)
    def add_commit(self,message,touched):
        """Remember a past task: its message and the (path, function) pairs it touched. Oldest first."""
        c=len(self.commits);self.commits.append(message.strip().split('\n')[0][:100]);self.msg.add(words(message))
        ks=sorted({self._k(p,f) for p,f in touched});self.touched.append(np.array(ks,dtype=np.int64));self._sealed=None
        for k in ks: self.by_key[k].append(c)
        return c
    def view(self,rows=None,past=None):
        """Restrict the memory to some rows and commits (newest first). Default: current code and every commit."""
        if self._sealed is None:
            self.key_of,self.bare_of,self.file_of=(np.array(x,dtype=np.int64) for x in(self._key,self._bare,self._file));self.cost=np.array(self._cost,float);self._sealed=True
        return View(self,sorted(self.current.values()) if rows is None else rows,range(len(self.commits)-1,-1,-1) if past is None else past)
    def find(self,task_text,budget_tokens=8000):
        """What this task needs from the current code, best value for its length first, within the budget. Each item says why."""
        return self.view().find(task_text,budget_tokens)

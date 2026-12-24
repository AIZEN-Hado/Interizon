"""Which notes about code are worth keeping when the memory has limited room.

An agent writes notes about functions it worked on. This module watches the project's commits and
says which of those functions are most likely to be edited again, so their notes stay and the rest
move to the archive. Two rules (experiment 209, WORTH.md), standard library only:

LearnedWorth   best measured: 47 signals weighted by model209.json. Needs full commit records from
               mine209.mine(repo, head), fed from the start of the history.
Worth          no training, no records, 96% as good at 10% room:
               edits, each fading by half every 400 commits
               x lines in the function
               x (edits of its file, fading by half every 100 commits) ** 0.3

    w = Worth()
    w.commit({'app/db.py::Pool.get': 41, 'app/db.py::connect': 12})      # item -> lines in it now
    w.commit({'app/db.py::Pool.get': 44}, gone=['app/db.py::connect'])
    w.keep(.10)           # best tenth of the items seen, best first
    w.keep(lines=2000)    # when a note costs as much room as its function has lines, length counts against it

    w = LearnedWorth()
    for record in mine209.mine('project/.git', 'HEAD'): w.commit(record)
    w.keep(.10)
"""
import json
import math
from pathlib import Path
import re

FIX=re.compile(r'\b(fix(e[sd])?|bug|regress\w*|issue|crash|broken|wrong|incorrect)\b|#\d+',re.I)
ADD=re.compile(r'\b(add(s|ed)?|implement\w*|support|new|allow\w*|feature|introduce\w*)\b',re.I)
TIDY=re.compile(r'\b(typo|docs?|docstrings?|comments?|pep8|flake8|lint|style|format\w*|black|isort|whitespace|cleanup|clean|'
                r'annotations?|typing|type|mypy|pyupgrade|rename\w*|remove\w*|deprecat\w*|drop|refactor\w*|simplif\w*)\b',re.I)
HALVES=(25,50,100,200,400,800,1600,3200)

def select(live,score,lines_of,cost,room,lines):
    """room: a share (.10) or a number of items (500). lines: a total of lines instead, best worth per line first."""
    if (room is None)==(lines is None): raise ValueError('give room or lines, not both')
    if lines is None:
        return sorted(live,key=score,reverse=True)[:math.ceil(room*len(live)) if isinstance(room,float) else room]
    out=[]
    for k in sorted(live,key=lambda k:score(k)-cost*math.log1p(lines_of(k)),reverse=True):
        if lines_of(k)>lines: break
        lines-=lines_of(k);out.append(k)
    return out

class Worth:
    """State grows by one small record per item. Only commits already passed to commit() can matter."""

    def __init__(self,half_life=400,file_half_life=100,warmth=.3,big=50):
        self.half_life,self.file_half_life,self.warmth,self.big=half_life,file_half_life,warmth,big
        self.now=0
        self.items={}      # item -> [faded edits, commit of last edit, lines, still exists]
        self.files={}      # path -> [faded edits, commit of last edit]

    def commit(self,edited,gone=(),moved=()):
        """One commit, in order. edited: {'path::name': lines}; gone: items deleted; moved: [(old path, new path)].

        Commits editing more than `big` items (reformatting, mass renames) update sizes but do not count as interest.
        """
        self.now+=1
        moved=dict(moved)
        if moved:
            self.files.update({moved[p]:v for p,v in [(p,self.files.pop(p)) for p in moved if p in self.files]})
            old={k:self.items.pop(k) for k in [k for k in self.items if k.split('::')[0] in moved]}
            for k,v in old.items():
                path,_,name=k.partition('::');self.items[f'{moved[path]}::{name}']=v
        for k in gone:
            if k in self.items: self.items[k][3]=0
        for k,lines in edited.items():
            if k in self.items: self.items[k][2]=lines
        if len(edited)>self.big: return
        for k,lines in edited.items():
            v=self.items.setdefault(k,[0.,self.now,lines,1])
            v[0]=self._faded(v,self.half_life)+1;v[1]=self.now;v[3]=1
        for path in sorted({k.split('::')[0] for k in edited}):
            v=self.files.setdefault(path,[0.,self.now])
            v[0]=self._faded(v,self.file_half_life)+1;v[1]=self.now

    def _faded(self,v,half_life):
        return v[0]*2**(-(self.now-v[1])/half_life)

    def score(self,item):
        """Log of the worth; higher is better. Raises KeyError for an item never seen."""
        v=self.items[item];f=self.files.get(item.split('::')[0],(0.,0))
        return math.log(self._faded(v,self.half_life)+1e-9)+math.log1p(v[2])+self.warmth*math.log(self._faded(f,self.file_half_life)+.02)

    def keep(self,room=None,lines=None):
        """Items to keep, best first. room: a share (.10) or a number of items (500). lines: total lines instead."""
        return select([k for k,v in self.items.items() if v[3]],self.score,lambda k:self.items[k][2],2,room,lines)

    def dump(self):
        return json.dumps(vars(self))

    @classmethod
    def load(cls,text):
        w=cls();vars(w).update(json.loads(text));return w

class LearnedWorth:
    """The same choice made by a Poisson regression trained on thirteen projects' histories."""

    def __init__(self,model=Path(__file__).parent/'model209.json',big=50):
        self.weights=json.loads(Path(model).read_text())['weights'];self.big=big
        self.now=self.time=0
        self.items=[]      # one record per function
        self.index={}      # path -> {function name: place in items}
        self.place={}      # path -> place in files
        self.files=[]      # [commit of last edit, faded edits, lines, folder]
        self.folders={}    # folder -> [commit of last edit, faded edits]
        self.named={}      # word -> files that mention it

    def _bump(self,faded,last):
        return [v*2**(-(self.now-last)/h)+1 for v,h in zip(faded,HALVES)]

    def commit(self,c):
        """One record from mine209.mine, in order: edited, gone, moved, author, time, text, sizes, spread."""
        self.now+=1;t=self.now;self.time=max(self.time,c['time']);edited=c['edited']
        for path,held,f in [(b,self.index.pop(a,{}),self.place.pop(a,None)) for a,b in c['moved']]:
            for i in self.index.get(path,{}).values(): self.items[i]['live']=0
            self.index[path]=held
            if f is not None: self.place[path]=f;self.files[f][3]=path.rpartition('/')[0]
        for path,size in c['sizes'].items():
            if path in self.place: self.files[self.place[path]][2]=size
        for w,k in c['spread'].items(): self.named[w]=self.named.get(w,0)+k
        find=lambda k:self.index.get(k.split('::')[0],{}).get(k.split('::')[1])
        for k in c['gone']:
            if find(k) is not None: self.items[find(k)]['live']=0
        for k,(size,_) in edited.items():
            if find(k) is not None: self.items[find(k)]['size']=size
        if not 0<len(edited)<=self.big: return
        title=c['text'].split('\n')[0];kind=[bool(r.search(title)) for r in (FIX,ADD,TIDY)];group=math.log(len(edited));here=[]
        for k,(size,born) in edited.items():
            path,name=k.split('::')
            if path not in self.place:
                self.place[path]=len(self.files);self.files.append([0,[0.]*len(HALVES),0,path.rpartition('/')[0]])
            f=self.place[path];self.files[f][2]=c['sizes'].get(path,self.files[f][2]);i=find(k)
            if i is None:
                i=self.index.setdefault(path,{})[name]=len(self.items)
                self.items.append(dict(first=t,last=t,born=born,gap=5000,short=0,size=size,size0=size,n=0,fix=0,add=0,tidy=0,group=0,
                                       authors=[],own=[0.]*len(HALVES),near={},name=name))
            else:
                x=self.items[i];x['gap']=t-x['last'];x['short']+=x['gap']<=20
            x=self.items[i];x['own']=self._bump(x['own'],x['last']);x.update(last=t,live=1,time=self.time,file=f,lastgroup=group)
            if c['author'] not in x['authors']: x['authors'].append(c['author'])
            for key,v in zip(('n','fix','add','tidy','group'),(1,*kind,group)): x[key]+=v
            here.append(i)
        touched={self.place[k.split('::')[0]] for k in edited}
        for f in touched: v=self.files[f];v[1]=self._bump(v[1],v[0]);v[0]=t
        for d in {self.files[f][3] for f in touched}: self.folders[d]=[t,self._bump(*reversed(self.folders.get(d,[0,[0.]*len(HALVES)])))]
        if len(here)<=20:
            for i in here:
                for j in here:
                    if i!=j: near=self.items[i]['near'];near[str(j)]=near.get(str(j),0)+1

    def scores(self):
        """{item: log of the expected number of edits soon, up to a constant} for every function that still exists."""
        L=math.log1p;t=self.now;faded=lambda last,v:[math.log(a*2**(-(t-last)/h)+.02) for a,h in zip(v,HALVES)]
        heat=[x['own'][3]*2**(-(t-x['last'])/HALVES[3])*x['live'] for x in self.items]
        count,warm,out={},{},{}
        for x in self.items: count[x['file']]=count.get(x['file'],0)+x['live']
        for path,held in self.index.items():
            for name,i in held.items():
                x=self.items[i]
                if not x['live']: continue
                f,n,short=x['file'],x['n'],name.rpartition('.')[2]
                if f not in warm: warm[f]=faded(*self.files[f][:2])+faded(*self.folders.get(self.files[f][3],[0,[0.]*len(HALVES)]))
                v=[L(t-x['first']),L(t-x['last']),L((self.time-x['time'])/86400),L(n),n/(t-x['first']+100)*100,L(len(x['authors'])),
                   x['fix']/n,x['add']/n,x['tidy']/n,L(x['size']),L(x['size'])-L(x['size0']),x['group']/n,x['lastgroup'],x['born'],L(x['gap']),
                   x['short']/n,'.' in name,short[0]=='_' and short[:2]!='__',short[:2]=='__',L(max(self.named.get(short,0),0)),L(count[f]),
                   L(self.files[f][2]),L(sum(w*heat[int(j)] for j,w in x['near'].items())/n)]+faded(x['last'],x['own'])+warm[f]
                out[f'{path}::{name}']=sum(a*b for a,b in zip(self.weights,v))
        return out

    def keep(self,room=None,lines=None):
        """As Worth.keep."""
        s=self.scores();size=lambda k:self.items[self.index[k.split('::')[0]][k.split('::')[1]]]['size']
        return select(list(s),s.get,size,1,room,lines)

    def dump(self):
        return json.dumps(vars(self))

    load=classmethod(Worth.load.__func__)

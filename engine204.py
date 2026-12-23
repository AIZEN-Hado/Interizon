"""The decay engine: did this change kill this statement? No language model is used.

1. canon   compares meaning, not text: annotations and private names are ignored
2. links   a word-to-code dictionary learned from which words and code co-occur
3. features  how much of the evidence for one statement was removed by one change
"""
import ast
import difflib,gzip,json,math,re
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from scipy import sparse
STOP=set('the a an of to is in for and or if it this that be as by with on are from not will can which when at used use param type return returns true false none default given any all may should was were has have its into than then only also other see e g i str int bool list dict'.split())
def sub(text):
    out=[]
    for w in re.findall(r'[A-Za-z]+|\d+',re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',text)):
        w=w.lower()
        for e in('ing','ed','es','s'):
            if w.endswith(e) and len(w)-len(e)>=4: w=w[:-len(e)];break
        out.append(w)
    return out
IDENT=re.compile(r'[A-Za-z_]\w*(?:\.\w+)*|\d+(?:\.\d+)?')
def idents(t): return set(IDENT.findall(t))
def codeish(s):
    q=set(re.findall(r'`+~?([^`<>\s]+)`+',s))|{w for w in IDENT.findall(s) if '_' in w or '.' in w or re.search(r'[a-z][A-Z]',w) or w.isdigit()}
    return q
class Canon(ast.NodeTransformer):
    """Drop what cannot change behaviour: annotations and names of private locals."""
    def __init__(self,m): self.m=m
    def visit_AnnAssign(self,n):
        self.generic_visit(n)
        return ast.Assign(targets=[n.target],value=n.value,lineno=0) if n.value is not None else None
    def visit_arg(self,n): n.annotation=None; return n
    def visit_Name(self,n):
        if n.id in self.m: n.id=self.m[n.id]
        return n
    def fix(self,n):
        n.returns=None
        self.generic_visit(n)
        n.body=[b for b in n.body if not(isinstance(b,ast.Expr) and isinstance(b.value,ast.Constant))] or [ast.Pass()]
        n.decorator_list=[d for d in n.decorator_list if 'overload' not in ast.unparse(d)]
        return n
    visit_FunctionDef=visit_AsyncFunctionDef=fix
def canon(code,memo={}):
    if code in memo: return memo[code]
    try: fn=ast.parse(code).body[0]
    except Exception: return code
    a=fn.args; params={p.arg for p in a.posonlyargs+a.args+a.kwonlyargs+[x for x in(a.vararg,a.kwarg) if x]}
    outer={n for x in ast.walk(fn) if isinstance(x,(ast.Global,ast.Nonlocal)) for n in x.names}
    m={}
    for x in ast.walk(fn):
        if isinstance(x,ast.Name) and isinstance(x.ctx,ast.Store) and x.id not in params|outer and x.id not in m: m[x.id]=f'local{len(m)}'
    try: out=ast.unparse(Canon(m).visit(fn))
    except Exception: out=code
    memo[code]=out
    return out

def rows(folder,repo,cap=None):
    out=[]
    for l in gzip.open(Path(folder)/f'{repo}.jsonl.gz','rt'):
        r=json.loads(l); r['a'],r['b']=(r['old'],r['old']) if r['same'] else (canon(r['old']),canon(r['new'])); out.append(r)
        if cap and len(out)>=cap: break
    return out
def bag(t): return set(sub(t))
class Dictionary:
    """Word-to-code links from co-occurrence of statements with the code they describe."""
    def __init__(self,rs,least=6):
        dv,cv={},{};di,dj,ci,cj=[],[],[],[];n=0;seen=set()
        for r in rs:
            code=None
            for t,k,s,ok in r['items']:
                key=(r['repo'],r['function'],s)
                if t!='statement' or key in seen: continue
                seen.add(key); code=code or sorted(bag(r['a']))
                for w in sorted(bag(s)-STOP): di.append(n);dj.append(dv.setdefault(w,len(dv)))
                for w in code: ci.append(n);cj.append(cv.setdefault(w,len(cv)))
                n+=1
        D=sparse.csr_matrix((np.ones(len(di)),(di,dj)),(n,len(dv)));C=sparse.csr_matrix((np.ones(len(ci)),(ci,cj)),(n,len(cv)))
        dn,cn=np.asarray(D.sum(0))[0],np.asarray(C.sum(0))[0]
        J=(D.T@C).tocoo(); keep=J.data>=least; i,j,v=J.row[keep],J.col[keep],J.data[keep]
        pmi=np.log(v*n/(dn[i]*cn[j])); npmi=pmi/-np.log(v/n)*(v/(v+5)); k=npmi>.05
        dw,cw=list(dv),list(cv); self.link=defaultdict(dict)
        for a,b,x in zip(i[k],j[k],npmi[k]): self.link[dw[a]][cw[b]]=float(x)
        self.idf={w:math.log((n+1)/(1+dn[dv[w]]))+.3 for w in dw}; self.cidf={w:math.log((n+1)/(1+cn[cv[w]]))+.3 for w in cw}; self.n=n
    def attention(self,text):
        att=defaultdict(float)
        for w in dict.fromkeys(sub(text)):
            if w in STOP: continue
            g=self.idf.get(w,8.); att[w]+=g
            for c,x in self.link.get(w,{}).items():
                if c!=w: att[c]+=g*x*x
        return att
def diff(a,b):
    x,y=a.split('\n'),b.split('\n');rem,add=[],[]
    for t,i,j,k,l in difflib.SequenceMatcher(None,x,y,autojunk=False).get_opcodes():
        if t!='equal': rem+=range(i,j);add+=range(k,l)
    return x,y,rem,add
NAMES=('neutral lost gained covered lost_id n_id ratio removed added size signature returns raises touches '
 'att_lost att_touched att_new line_removed top_removed top_share sup_drop words any_gone subject_lines subject_first subject_gone subject_sig use_drop').split()
def prepare(r):
    x,y,rem,add=diff(r['a'],r['b'])
    lx=[Counter(sub(l)) for l in x]; ly=[Counter(sub(l)) for l in y]
    ca,cb=sum(lx,Counter()),sum(ly,Counter())
    R,A=set().union(*[set(lx[i]) for i in rem]) if rem else set(),set().union(*[set(ly[i]) for i in add]) if add else set()
    sig=next((i for i,l in enumerate(x) if 'def ' in l),0)
    words=[re.findall(r'[A-Za-z_]\w*',l) for l in x]; where={}
    for i,l in enumerate(words):
        for t in set(l): where.setdefault(t,[]).append(i)
    after=Counter(t for l in y for t in re.findall(r'[A-Za-z_]\w*',l)); before=Counter(t for l in words for t in l)
    head=lambda z:next((l for l in z if 'def ' in l),''); seg=lambda h,t:next((p.strip() for p in re.split(r',\s*(?![^\[({]*[\])}])',h[h.find('(')+1:]) if re.match(r'\W*'+re.escape(t)+r'\b',p)),'')
    return dict(where=where,after=after,before=before,h0=head(x),h1=head(y),seg=seg,x=x,rem=set(rem),add=add,lx=lx,ca=ca,cb=cb,R=R,A=A,ia=idents(r['a']),ib=idents(r['b']),sig=float(sig in rem),
      ret=min(sum('return' in x[i] or 'yield' in x[i] for i in rem),3)/3,rai=min(sum('raise' in x[i] or 'except' in x[i] for i in rem),3)/3)
PLAIN=set('def return if else for in is not and or none true false self cls import from as with try except raise yield lambda pass class while the a an of to be by on at it this that all any'.split())
def subject(text,c):
    """Follow the names a sentence shares with the code, common words included."""
    raw=[t for t in dict.fromkeys(re.findall(r'[A-Za-z_]\w*',text)) if t in c['where'] and t.lower() not in PLAIN and len(t)>1]
    if not raw: return [0.,0.,0.,0.,0.,0.]
    n=len(c['x']); share=[sum(i in c['rem'] for i in c['where'][t])/len(c['where'][t]) for t in raw]
    w=[math.log((n+1)/len(c['where'][t]))+.2 for t in raw]; first=raw[0]
    gone=[t not in c['after'] for t in raw]
    a,b=c['seg'](c['h0'],first),c['seg'](c['h1'],first)
    return [float(any(gone)),sum(p*q for p,q in zip(share,w))/sum(w),share[0],float(gone[0]),float(bool(a) and a!=b),
            sum(max(0,c['before'][t]-c['after'][t])/c['before'][t]*q for t,q in zip(raw,w))/sum(w)]
def features(text,c,r,D):
    w=[t for t in dict.fromkeys(sub(text)) if t not in STOP]; g=[D.idf.get(t,8.) for t in w]; tot=sum(g) or 1
    f=lambda p:sum(v for t,v in zip(w,g) if p(t))/tot
    ids=codeish(text); has=lambda t,s:t in s or t.split('.')[-1] in s
    ido=[t for t in ids if has(t,c['ia'])]; n=len(c['x'])
    att=D.attention(text)
    old={t:att[t]*D.cidf.get(t,8.) for t in c['ca'] if t in att}; s=sum(old.values()) or 1e-9
    new={t:att[t]*D.cidf.get(t,8.) for t in c['cb'] if t in att}
    line=[sum(old.get(t,0) for t in l)/(1+len(l))**.5 for l in c['lx']]; ls=sum(line) or 1e-9
    top=max(range(n),key=lambda i:line[i]) if n else 0
    return [float(r['a']==r['b']),f(lambda t:t in c['ca'] and t not in c['cb']),f(lambda t:t not in c['ca'] and t in c['cb']),f(lambda t:t in c['ca']),
      sum(not has(t,c['ib']) for t in ido)/max(len(ids),1),min(len(ids),6),min((len(c['rem'])+len(c['add']))/n,3),len(c['rem'])/n,min(len(c['add'])/n,3),math.log(n),
      c['sig'],c['ret'],c['rai'],math.log1p(r['touches']),
      sum(v for t,v in old.items() if t not in c['cb'])/s,sum(v for t,v in old.items() if t in c['R'])/s,sum(v for t,v in new.items() if t not in c['ca'])/s if s>1e-6 else 0,
      sum(line[i] for i in c['rem'])/ls,float(top in c['rem']),line[top]/ls if n else 0,math.log1p(s)-math.log1p(sum(new.values())),min(len(w),30)/10,*subject(text,c)]
def table(rs,D):
    X,Y,M=[],[],[]
    for r in rs:
        c=prepare(r)
        for t,k,s,ok in r['items']: X.append(features(s,c,r,D));Y.append(not ok);M.append((r['repo'],t,k,r['same'],r['function']))
    return np.nan_to_num(np.array(X,float),posinf=5),np.array(Y),M

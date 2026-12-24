"""Mine real past coding tasks from bare Git clones for experiment 210.

A task is a non-merge commit that changed 1-8 existing functions in non-test Python files. What the
memory may hold is taken from the task's own parent: the functions in the parent's tree and the
commits reachable from the parent. Nothing else is written next to a task.
usage: mine210.py REPOS OUT name,name,...
"""
import ast,hashlib,json,pickle,random,re,subprocess,sys,time,warnings
from pathlib import Path
warnings.filterwarnings('ignore')
sys.setrecursionlimit(10000)
WINDOW,DEPTH,TASKS=2000,2500,80
TOP={'test','tests','testing','t'}
def is_code(p):
    q=p.split('/')
    return p.endswith('.py') and q[0] not in TOP and 'tests' not in q and not re.match(r'test_|conftest\.py$|tests?\.py$',q[-1]) and not q[-1].endswith('_test.py')
def norm(p): return p[4:] if p.startswith('src/') else p
TRAILER=re.compile(r'^\s*(change-id|signed-off-by|co-authored-by|reviewed-by|reviewed-on|approved-by|acked-by|tested-by|cc|git-svn-id)\b.*$',re.I|re.M)
def clean(m): return re.sub(r'\(cherry picked from.*?\)','',TRAILER.sub('',m)).strip()
class Git:
    def __init__(self,d):
        self.d=str(d);self.p=subprocess.Popen(['git','-C',self.d,'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE);self.blobs={};self.text={}
    def run(self,*a): return subprocess.run(['git','-C',self.d,*a],capture_output=True,check=True).stdout.decode('utf8','replace')
    def read(self,sha):
        self.p.stdin.write(sha.encode()+b'\n');self.p.stdin.flush();h=self.p.stdout.readline().split()
        if h[-1]==b'missing': return ''
        b=self.p.stdout.read(int(h[2]));self.p.stdout.read(1);return b.decode('utf8','replace')
    def functions(self,sha):
        """{qualified name: hash of source}; nested functions belong to the one around them."""
        if sha in self.blobs: return self.blobs[sha]
        src=self.read(sha);out={}
        try: tree=ast.parse(src)
        except Exception: tree=None
        if tree is not None:
            lines=re.split(r'\r\n|\r|\n',src)
            def walk(body,pre):
                for n in body:
                    if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                        a=min([n.lineno]+[d.lineno for d in n.decorator_list]);t='\n'.join(lines[a-1:n.end_lineno]);q=pre+n.name;k=q;i=2
                        while k in out: k=f'{q}#{i}';i+=1
                        h=hashlib.sha1(t.encode('utf8','replace')).hexdigest()[:16];out[k]=h;self.text.setdefault(h,t)
                    elif isinstance(n,ast.ClassDef): walk(n.body,pre+n.name+'.')
                    elif isinstance(n,(ast.If,ast.Try,ast.With)):
                        walk(n.body,pre)
                        for x in getattr(n,'handlers',[]): walk(x.body,pre)
                        walk(getattr(n,'orelse',[]),pre);walk(getattr(n,'finalbody',[]),pre)
            walk(tree.body,'')
        self.blobs[sha]=out;return out
def mine(repos,name,head):
    t0=time.time();g=Git(Path(repos)/f'{name}.git')
    total=int(g.run('rev-list','--count','--no-merges',head));window=min(WINDOW,total//2)
    raw=g.run('log','--no-merges','--no-renames','--raw','--no-abbrev',f'-n{window+DEPTH}','--format=%x01%H%x02%P%x02%B%x03',head)
    commits,order={},[]
    for part in raw.split('\x01')[1:]:
        h,rest=part.split('\x03',1);sha,par,msg=h.split('\x02');par=par.split();old,new,keep={},{},{}
        touched,edited=[],[]
        for l in rest.strip().split('\n'):
            if not l.startswith(':'): continue
            meta,path=l.split('\t',1);_,_,a,b,st=meta.split(' ')
            if not is_code(path): continue
            A=g.functions(a) if a.strip('0') else {};B=g.functions(b) if b.strip('0') else {}
            if not A and a.strip('0') or not B and b.strip('0'): 
                if st=='M' and (not A)!=(not B): continue      # one side does not parse
            for k in sorted(set(A)|set(B)):
                if A.get(k)!=B.get(k):
                    touched.append((norm(path),k))
                    if k in A: edited.append((path,k))
        commits[sha]=(clean(msg),touched,edited,par[0] if len(par)==1 else None);order.append(sha)
    t1=time.time()
    ok=[s for s in order[:window] if 1<=len(commits[s][2])<=8 and commits[s][3] and len(re.findall(r'[A-Za-z]{2,}',commits[s][0]))>=5]
    pick=sorted(random.Random(f'210 {name}').sample(ok,min(TASKS,len(ok))),key=order.index)
    rows,where,tasks={},[],[];cid={s:i for i,s in enumerate(order)}
    for s in pick:
        msg,_,edited,par=commits[s];live=[]
        for l in g.run('ls-tree','-r',par).split('\n'):
            if not l: continue
            meta,path=l.split('\t',1);mode,kind,blob=meta.split()
            if kind!='blob' or mode=='120000' or not is_code(path): continue
            for q,h in g.functions(blob).items():
                r=rows.setdefault((path,q,h),len(rows))
                if r==len(where): where.append((path,q,h))
                live.append(r)
        past=[cid[x] for x in g.run('rev-list','--no-merges',f'-n{DEPTH}',par).split() if x in cid]
        assert cid[s] not in past
        key={where[r][:2]:r for r in live};need=[key[e] for e in edited if e in key]
        assert len(need)==len(edited),(name,s)
        tasks.append(dict(sha=s,text=msg,need=sorted(need),live=sorted(live),past=past))
    out=dict(name=name,functions=[(p,q,g.text[h]) for p,q,h in where],commits=[(commits[s][0],commits[s][1]) for s in order],tasks=tasks,eligible=len(ok),window=window)
    print(f'{name:12} commits {len(order)} eligible {len(ok)} tasks {len(tasks)} versions {len(where)} live {len(tasks[0]["live"])} log {t1-t0:.0f}s all {time.time()-t0:.0f}s',flush=True)
    return out
if __name__=='__main__':
    repos,out,names=sys.argv[1:4];heads=json.load(open(Path(__file__).with_name('heads204.json')))
    for n in names.split(','):
        f=Path(out)/f'{n}.pkl'
        if not f.exists(): pickle.dump(mine(repos,n,heads[n]),open(f,'wb'))

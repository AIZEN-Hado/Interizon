"""Mine facts about functions, and when they stop being true, from Git history.

mine204.py REPO_DIR OUT_DIR train|test
"""
import ast
from bisect import bisect_right
from collections import Counter,defaultdict
from difflib import SequenceMatcher
from hashlib import sha256
import gzip
import json
from multiprocessing import Pool
from pathlib import Path
import random
import re
import subprocess
import sys
import warnings

SPLIT={'train':'flask requests click jinja scrapy celery pytest networkx pandas django aiohttp rich sphinx'.split(),
       'test':'werkzeug httpx black pydantic matplotlib scikit-learn sqlalchemy'.split()}
START='2018-01-01'
STEP=60*86400
HORIZONS=(1,3,6,12)          # 2, 6, 12 and 24 months
MAX_FILES=450
MAX_PAIRS=3
MAX_FACTS=8
MAX_ROWS=30000
warnings.filterwarnings('ignore')

def git(repo,*args,**kw):
    return subprocess.run(['git','-C',str(repo),*args],capture_output=True,check=True,**kw).stdout

def coin(*key):
    return int(sha256('|'.join(map(str,key)).encode()).hexdigest()[:12],16)/16**12

def name_of(node):
    if isinstance(node,ast.Name): return node.id
    if isinstance(node,ast.Attribute):
        left=name_of(node.value)
        return f'{left}.{node.attr}' if left else node.attr
    return ''

def facts(fn):
    """Checkable statements about one function, as (kind, content)."""
    out=set()
    a=fn.args
    named=a.posonlyargs+a.args
    for p in named+a.kwonlyargs:
        if p.arg not in ('self','cls'):
            out.add(('accepts',p.arg))
    for p,d in [*zip(named[len(named)-len(a.defaults):],a.defaults),*[(p,d) for p,d in zip(a.kwonlyargs,a.kw_defaults) if d is not None]]:
        out.add(('default',f'{p.arg} {ast.unparse(d)[:60]}'))
    for d in fn.decorator_list:
        out.add(('decorator',name_of(d.func if isinstance(d,ast.Call) else d)))
    for node in ast.walk(fn):
        if isinstance(node,ast.Call) and name_of(node.func): out.add(('calls',name_of(node.func)))
        elif isinstance(node,ast.Raise) and node.exc is not None:
            out.add(('raises',name_of(node.exc.func if isinstance(node.exc,ast.Call) else node.exc)))
        elif isinstance(node,ast.ExceptHandler) and node.type is not None:
            for t in (node.type.elts if isinstance(node.type,ast.Tuple) else [node.type]): out.add(('catches',name_of(t)))
        elif isinstance(node,ast.Return) and node.value is not None and len(ast.unparse(node.value))<=60:
            out.add(('returns',ast.unparse(node.value)))
        elif isinstance(node,(ast.Assign,ast.AnnAssign)):
            for t in (node.targets if isinstance(node,ast.Assign) else [node.target]):
                if isinstance(t,ast.Attribute): out.add(('sets',name_of(t)))
        elif isinstance(node,ast.Constant) and isinstance(node.value,(str,int,float)) and 2<=len(str(node.value))<=40 and not isinstance(node.value,bool):
            out.add(('uses value',str(node.value)))
    return {(k,c) for k,c in out if c.strip()}

def functions(text):
    """qualified name -> (code without docstring, code hash, docstring, facts)"""
    try:
        tree=ast.parse(text)
    except (SyntaxError,ValueError,RecursionError,MemoryError):
        return {}
    out={}
    def visit(node,prefix):
        for child in node.body if hasattr(node,'body') and isinstance(node.body,list) else ():
            if isinstance(child,ast.ClassDef): visit(child,prefix+child.name+'.')
            elif isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef)):
                doc=ast.get_docstring(child) or ''
                if doc: child.body=child.body[1:] or [ast.Pass()]
                try: code=ast.unparse(child)
                except (RecursionError,ValueError): continue
                if 40<=len(code)<=12000 and prefix+child.name not in out:
                    out[prefix+child.name]=(code,sha256(code.encode()).hexdigest()[:16],doc,facts(child))
    visit(tree,'')
    return out

def sentences(doc):
    """Plain prose statements from a docstring."""
    out=[]
    for block in re.split(r'\n\s*\n',doc):
        lines=[l.strip() for l in block.split('\n')]
        if any(l.startswith(('>>>','...','.. ','|','+--','===','---')) for l in lines): continue
        text=re.sub(r'\s+',' ',' '.join(lines)).strip()
        out += [s.strip() for s in re.split(r'(?<=[.!?])\s+(?=[A-Z:`"(])',text)]
    return [s for s in out if 4<=len(re.findall(r'[A-Za-z]{2,}',s))<=60]

def plain(s):
    s=re.sub(r':[a-z:]+:`~?([^`<]*)[^`]*`',r'\1',s)
    return re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()

def alive(sentence,new):
    a=plain(sentence)
    whole=' '.join(map(plain,new))
    return a in whole or any(SequenceMatcher(None,a,plain(b),autojunk=False).ratio()>=.9 for b in new)

def mine(args):
    path,out,seed=args
    name=path.stem
    rng=random.Random(f'204:{name}')
    pins=json.loads((Path(__file__).with_name('heads204.json')).read_text())
    head=pins[name]
    log=[l.split() for l in git(path,'log','--first-parent',f'--since={START}','--format=%H %ct',head).decode().splitlines()][::-1]
    marks=[]
    for h,t in log:
        if not marks or int(t)-marks[-1][1]>=STEP: marks.append((h,int(t)))
    # files touched per first-parent commit, for change counts
    touched=defaultdict(list)
    stamp=0
    for line in git(path,'log','--first-parent','-m',f'--since={START}','--format=@%ct','--name-only',head).decode('utf8','replace').splitlines():
        if line.startswith('@'): stamp=int(line[1:])
        elif line.endswith('.py'): touched[line].append(stamp)
    for v in touched.values(): v.sort()
    trees=[]
    for h,t in marks:
        tree={}
        for line in git(path,'ls-tree','-r',h).decode('utf8','replace').splitlines():
            meta,f=line.split('\t',1)
            if f.endswith('.py') and not re.search(r'(^|/)(tests?|testing|docs?|examples?|benchmarks?|asv_bench|doc|scripts|tools|vendor|_vendor|packages)(/|$)|(^|/)(test_|conftest|setup\.py)',f):
                tree[f]=meta.split()[2]
        trees.append(tree)
    names=sorted({f for t in trees for f in t},key=lambda f:coin(name,f))[:MAX_FILES]
    keep=set(names)
    shas=sorted({s for t in trees for f,s in t.items() if f in keep})
    raw=git(path,'cat-file','--batch',input='\n'.join(shas).encode())
    parsed={}
    pos=0
    for s in shas:
        end=raw.index(b'\n',pos)
        size=int(raw[pos:end].split()[2])
        parsed[s]=functions(raw[end+1:end+1+size].decode('utf8','replace'))
        pos=end+2+size
    del raw
    changed=defaultdict(list)
    steady=[]
    tally=Counter()
    for f in names:
        for i in range(len(marks)):
            if f not in trees[i]: continue
            for k in HORIZONS:
                if i+k>=len(marks): continue
                if f not in trees[i+k]:
                    tally['file gone']+=1
                    continue
                a,b=trees[i][f],trees[i+k][f]
                if a==b:
                    tally['file same']+=len(parsed[a])
                    continue
                for q,old in parsed[a].items():
                    new=parsed[b].get(q)
                    if new is None: tally['function gone']+=1
                    elif new[1]==old[1]:
                        tally['function same']+=1
                        if old[2] and new[2] and coin(name,f,q,i,k)<.02: steady.append((f,q,i,k))
                    else:
                        tally['function changed']+=1
                        changed[f,q].append((i,k))
    rows=[]
    def emit(f,q,i,k,same):
        old,new=parsed[trees[i][f]][q],parsed[trees[i+k][f]][q]
        t0,t1=marks[i][1],marks[i+k][1]
        n=bisect_right(touched[f],t1)-bisect_right(touched[f],t0)
        base=dict(repo=name,file=f,function=q,start=i,span=k,days=(t1-t0)//86400,touches=n,same=same)
        items=[]
        if not same:
            fs=sorted(old[3])
            rng.shuffle(fs)
            items += [('fact',a,b,(a,b) in new[3]) for a,b in fs[:MAX_FACTS]]
        if new[2]:
            later=sentences(new[2])+[new[2]]
            ss=sentences(old[2])
            rng.shuffle(ss)
            items += [('statement','statement',s,alive(s,later)) for s in ss[:4]]
        if items: rows.append(base|dict(old=old[0],new=new[0],items=items))
    for key in sorted(changed):
        for i,k in rng.sample(changed[key],min(MAX_PAIRS,len(changed[key]))): emit(*key,i,k,False)
    for s in rng.sample(sorted(steady),min(1500,len(steady))): emit(*s,True)
    rng.shuffle(rows)
    rows=rows[:MAX_ROWS]
    with gzip.open(Path(out)/f'{name}.jsonl.gz','wt') as h:
        for r in rows: h.write(json.dumps(r)+'\n')
    info=dict(repo=name,head=head,snapshots=len(marks),files=len(names),blobs=len(shas),rows=len(rows),tally=dict(tally))
    print(json.dumps(info),flush=True)
    return info

if __name__=='__main__':
    root,out,part=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
    out.mkdir(parents=True,exist_ok=True)
    with Pool(2) as pool:
        info=pool.map(mine,[(root/f'{n}.git',out,204) for n in SPLIT[part]],chunksize=1)
    (out/'manifest.json').write_text(json.dumps(info,indent=1))

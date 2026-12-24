"""Which code changes did each memory run through?

A change is one edited block inside a function whose meaning changed. A memory
is tied to it if it executed the edited lines ("hit"), another part of the same
function ("near"), or the same file whose top level changed ("top").
"""
import ast,difflib,re
from pathlib import Path
from engine204 import canon

KINDS=('hit','near','top')
FEATURES=('hit near top removed added insert signature returns raises branch text number call deleted spread rare lines').split()

def functions(source):
    """Outermost functions and methods: name -> (first line, last line, node)."""
    try: tree=ast.parse(source)
    except (SyntaxError,ValueError): return None,{}
    out={}
    def walk(body,prefix):
        for n in body:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                first=min([n.lineno]+[d.lineno for d in n.decorator_list])
                out[prefix+n.name]=(first,n.end_lineno,n)          # a later definition wins, as at run time
            elif isinstance(n,ast.ClassDef): walk(n.body,prefix+n.name+'.')
            elif isinstance(n,(ast.If,ast.Try,ast.With)):
                for part in ('body','orelse','finalbody'): walk(getattr(n,part,[]) or [],prefix)
                for h in getattr(n,'handlers',[]): walk(h.body,prefix)
    walk(tree.body,'')
    return tree,out

def quiet(source,tree):
    """Lines with docstrings, comments and spacing blanked, so only code is compared."""
    lines=source.split('\n')
    for n in ast.walk(tree):
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Module)) and n.body:
            d=n.body[0]
            if isinstance(d,ast.Expr) and isinstance(d.value,ast.Constant) and isinstance(d.value.value,str):
                for i in range(d.lineno-1,d.end_lineno): lines[i]=''
    return ['' if re.match(r'\s*(#.*)?$',l) else re.sub(r'\s+',' ',l.strip()) for l in lines]

def describe(old,new,signature,deleted):
    a,b=' '.join(old),' '.join(new);both=a+' '+b
    word=lambda p:float(bool(re.search(p,both)))
    strings=lambda t:sorted(re.findall(r'"[^"]*"|\'[^\']*\'',t));numbers=lambda t:sorted(re.findall(r'\b\d[\d.]*\b',t))
    return dict(removed=min(len(old),20)/20,added=min(len(new),20)/20,insert=float(not old),signature=float(signature),returns=word(r'\b(return|yield)\b'),
                raises=word(r'\b(raise|except|assert|warn)'),branch=word(r'\b(if|elif|else|while|for)\b'),text=float(strings(a)!=strings(b)),
                number=float(numbers(a)!=numbers(b)),call=float(sorted(re.findall(r'(\w+)\(',a))!=sorted(re.findall(r'(\w+)\(',b))),deleted=float(deleted))

def blocks(x,y,base):
    """Edited blocks as (line numbers in the old file, old lines, new lines)."""
    keep=[i for i,l in enumerate(x) if l];new=[l for l in y if l];old=[x[i] for i in keep]
    for t,i,j,k,l in difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes():
        if t=='equal': continue
        where=[keep[z] for z in range(i,j)] or [keep[z] for z in (i-1,) if 0<=z<len(keep)] or [keep[0]]
        yield {base+z for z in where},old[i:j],new[k:l]

def changes(site_a,site_b,files):
    """All edited blocks in the files that memories touched."""
    moved=None;out=[]
    for f in sorted(files):
        src=(Path(site_a)/f).read_text('utf8','replace');tree,fa=functions(src)
        if tree is None: continue
        q=Path(site_b)/f
        srcb=q.read_text('utf8','replace') if q.exists() else ''
        if src==srcb: continue
        treeb,fb=functions(srcb)
        if treeb is None: continue
        la,lb=quiet(src,tree),quiet(srcb,treeb);inside=set()
        for name,(s,e,node) in fa.items():
            inside|=set(range(s,e+1))
            if name not in fb:
                body=[l for l in la[s-1:e] if l]
                out.append(dict(file=f,function=name,span=(s,e),lines=set(range(s,e+1)),x=describe(body[:20],[],True,True)));continue
            sb,eb,nb=fb[name];x,y=la[s-1:e],lb[sb-1:eb]
            if [l for l in x if l]==[l for l in y if l]: continue
            try:
                if canon(ast.unparse(node))==canon(ast.unparse(nb)): continue
            except Exception: pass
            head=node.body[0].lineno
            for where,o,n in blocks(x,y,s):
                out.append(dict(file=f,function=name,span=(s,e),lines=where,x=describe(o,n,min(where)<head,False)))
        insideb=set()
        for s,e,_ in fb.values(): insideb|=set(range(s,e+1))
        top=lambda ls,skip:[l for i,l in enumerate(ls,1) if l and i not in skip]
        ta,tb=top(la,inside),top(lb,insideb)
        if ta!=tb:
            o=[];n=[]
            for t,i,j,k,l in difflib.SequenceMatcher(None,ta,tb,autojunk=False).get_opcodes():
                if t!='equal': o+=ta[i:j];n+=tb[k:l]
            code=[z for z in o+n if not re.match(r'(from|import)\b|__all__|"[\w.]+",?$|\'[\w.]+\',?$|[()\[\]{},]*$|\w+,$',z)]
            if code: out.append(dict(file=f,function='<top>',span=(0,0),lines=set(),x=describe(o,n,False,False)))
    return out

def ties(memories,edits):
    """For each memory: [(edit, kind)]."""
    byfile={}
    for h,c in enumerate(edits): byfile.setdefault(c['file'],[]).append(h)
    out=[]
    for m in memories:
        t=[]
        for f,ls in m['lines'].items():
            if f not in byfile: continue
            ran=set(ls)
            for h in byfile[f]:
                c=edits[h]
                if c['function']=='<top>': t.append((h,2))
                elif ran&c['lines']: t.append((h,0))
                elif any(c['span'][0]<=l<=c['span'][1] for l in ran): t.append((h,1))
        out.append(t)
    return out

"""BranchLedger CPU reference. Python 3.10+. Timestamps are integers.
One trusted stream per key. Actor is a subject for preferences and a
reporter for event facts. Source identifies evidence, not authority.
Only the raw journal persists. Derived indexes are rebuilt at startup.
"""
import re, sqlite3, unicodedata
from collections import defaultdict, Counter
from bisect import bisect_left, bisect_right
from functools import reduce
from operator import or_

U,POS,NEG,BOTH = range(4)
verbs = {"likes":1,"enjoys":1,"loves":1,"hates":2,"dislikes":2,"avoids":2}

def encode_event(text, actor, timestamp, polarity=None, source="self"):
    s=unicodedata.normalize("NFKC",text).casefold().strip().rstrip(".")
    s=" ".join(s.split())
    m=re.fullmatch(r"(\w+) (likes|enjoys|loves|hates|dislikes|avoids) (\w+)",s)
    if m and m[1]==actor:
        sign=verbs[m[2]]
        if polarity is not None and polarity!=sign: return None
        return ("pref",actor,m[3]),sign
    if polarity not in (None,POS): return None
    m=re.fullmatch(r"(\w+) gave (\w+) to (\w+)",s)
    if m: return ("give",*m.groups()),1
    m=re.fullmatch(r"(\w+) received (\w+) from (\w+)",s)
    if m: return ("give",m[3],m[2],m[1]),1
    m=re.fullmatch(r"(\w+) follows (\w+)",s)
    if m: return ("edge",*m.groups()),1
    return None

class Ledger:
    encoder=staticmethod(encode_event)
    def __init__(self,path=":memory:",depth=6):
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS log(id INTEGER PRIMARY KEY, text, actor, t, pol, src)")
        self.depth=depth
        self.times=defaultdict(list)
        self.evidence=defaultdict(list)
        self.edges=defaultdict(set)
        self.counts={}
        self.pending=[]
        for row in self.db.execute("SELECT * FROM log ORDER BY id"): self.apply(*row)

    def write_memory(self,text,actor,t,pol=None,src="self"):
        args=(text,actor,t,pol,src)
        with self.db:
            i=self.db.execute("INSERT INTO log(text,actor,t,pol,src) VALUES(?,?,?,?,?)",args).lastrowid
        self.apply(i,*args)
        return i

    def apply(self,i,text,actor,t,pol,src):
        x=self.encoder(text,actor,t,pol,src)
        if not x:
            self.pending.append(i)
            return
        k,b=x
        ts=self.times[k]
        old=ts[-1][1] if ts else U
        j=bisect_left(ts,(t,))
        if j<len(ts) and ts[j][0]==t: ts[j]=(t,ts[j][1]|b)
        else: ts.insert(j,(t,b))
        self.evidence[k,t].append((i,b,src))
        if k[0]=="edge": self.edges[k[1]].add((k[2],t))
        new=ts[-1][1]
        if k[0]=="pref" and old!=new and re.fullmatch(r"x\d+",k[2]):
            leaf=int(k[2][1:])
            if k[2]!=f"x{leaf}" or leaf>=2**self.depth: return
            node=2**self.depth+leaf
            size=1
            while node:
                c=self.counts.setdefault((actor,node),[size,0,0,0])
                c[old]-=1
                c[new]+=1
                node//=2
                size*=2

    def query_memory(self,k,t=float("inf"),known=None):
        ts=self.times.get(k,())
        j=bisect_right(ts,(t,4))
        for u,b in reversed_slice(ts,j):
            ev=self.evidence[k,u]
            if known is not None: ev=[e for e in ev if e[0]<=known]
            if ev: return reduce(or_,(e[1] for e in ev),0),[e[0] for e in ev]
        return U,[]

    def reach(self,a,h,t):
        front={a}
        for _ in range(h):
            front={b for v in front for b,u in self.edges.get(v,()) if u<=t}
        return front

    def group(self,a,node=1):
        size=2**(self.depth+1-node.bit_length())
        return tuple(self.counts.get((a,node),(size,0,0,0)))

    def consolidate_sleep_cycle(self,a):
        # Immutable snapshot code. Empty subtrees are explicit unknowns.
        out=[]
        def visit(v):
            c=self.group(a,v)
            if max(c)==sum(c): out.append((v,c.index(max(c))))
            else:
                visit(2*v)
                visit(2*v+1)
        visit(1)
        return out

def reversed_slice(rows,j):
    for i in range(j-1,-1,-1): yield rows[i]

def repair(text, actor):
    """Optional adjacent-transposition recovery. Requires an unambiguous sign."""
    w=text.casefold().split()
    if len(w)!=3 or w[0]!=actor or w[1] in verbs: return text
    v=w[1]
    options={v[:i]+v[i+1]+v[i]+v[i+2:] for i in range(len(v)-1)} & verbs.keys()
    if len({verbs[o] for o in options})==1: w[1]=min(options)
    return " ".join(w)

def pack_snapshot(db,actor):
    """Preorder 0 = split, 1ss = uniform. Global leading 0 = flat, 1 = tree.
    Depth and vocabulary live in external schema. Reference string bit writer."""
    def tree(v):
        c=db.group(actor,v)
        if max(c)==sum(c): return '1'+format(c.index(max(c)),'02b')
        return '0'+tree(2*v)+tree(2*v+1)
    n=1<<db.depth
    bits=tree(1)
    if len(bits)>=2*n:
        bits='0'+''.join(format(db.group(actor,n+j).index(1),'02b') for j in range(n))
    else: bits='1'+bits
    bits+='0'*(-len(bits)%8)
    return int(bits,2).to_bytes(len(bits)//8,'big')

def unpack_snapshot(data,depth):
    bits=iter(''.join(format(x,'08b') for x in data))
    def symbol(): return int(next(bits)+next(bits),2)
    def visit(d):
        if next(bits)=='1': return [symbol()]*(1<<d)
        if d==0: raise ValueError("illegal split")
        return visit(d-1)+visit(d-1)
    return visit(depth) if next(bits)=='1' else [symbol() for _ in range(1<<depth)]

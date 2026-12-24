import json,gzip
from pathlib import Path
def pairs(runs):
    """Every usable memory with its truth: did the same code give the same answers in the later release?"""
    runs=Path(runs);cache={}
    def L(p):
        return json.load(gzip.open(p,'rt'))
    for meta in sorted(runs.glob('*.meta.json')):
        m=json.loads(meta.read_text());a=str(runs/f"{m['name']}-{m['a']}");ab=str(meta)[:-10]
        if a not in cache:
            cache.clear();one=L(a+'.a1.gz');two={r['id']:r['out'] for r in L(a+'.a2.gz')};keep=[]
            for r in one:
                o,p=r['out'],two.get(r['id'])
                if not o or o!=p or not r['lines']: continue
                if not any(x['t'] and x['t'][0]!='!' for x in o) or any(x['t'].startswith(('!NameError','!module')) for x in o): continue
                keep.append(r)
            cache[a]=keep
        b1,b2=({r['id']:r['out'] for r in L(ab+x)} for x in('.b1.gz','.b2.gz'));out=[]
        gone=0
        for r in cache[a]:
            p,q=b1.get(r['id']),b2.get(r['id'])
            if p is None or p!=q: continue      # timed out or unstable: truth unknown
            if p and any(x['t'].startswith(('!NameError','!module')) for x in p): gone+=1;continue
            out.append(dict(r,dead=p!=r['out'],later=p))
        m['gone']=gone
        yield m,out

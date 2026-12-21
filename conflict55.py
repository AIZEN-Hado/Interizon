"""Direction-specific tables learned from isolated examples. Unknown scope is explicit."""
import json,itertools,re,tempfile
from collections import Counter
from pathlib import Path
from provisional import Store
from role53 import REAL,PREFIX
from pairs49 import TRUE,SUFFIX

def norm(s):
    return ' '.join(re.findall(r"\w+",s.casefold()))

def fit(pos,neg):
    d={'':True}
    for v,items in [(True,pos),(False,neg)]:
        for s in items:
            key=norm(s)
            assert d.setdefault(key,v)==v
    return d

left,right=fit(REAL,PREFIX),fit(TRUE,SUFFIX)
def fields(e):
    lo,hi=e['span']
    return norm(re.split(r'\bi\b',e['text'][:lo],flags=re.I)[0]),norm(e['text'][hi:])

def decide(e):
    l,r=fields(e)
    a,b=left.get(l),right.get(r)
    if False in (a,b):return False
    if a and b:return True
    return None

def resolve(events,judge=decide):
    """Return (state, sign, support ids) with conflict distinct from unknown."""
    pending=[]
    for e in events:
        status=judge(e)
        if status is False:continue
        if status is None:
            pending.append(e)
            continue
        conflict=next((p for p in pending if p['sign']!=e['sign']),None)
        if conflict:return 'C',0,(conflict['ingestion'],e['ingestion'])
        return 'D',e['sign'],(e['ingestion'],)
    if pending:
        p=pending[0]
        other=next((x for x in pending if x['sign']!=p['sign']),None)
        if other:return 'C',0,(p['ingestion'],other['ingestion'])
        return 'P',p['sign'],(p['ingestion'],)
    return 'U',0,()

def cases(pos=REAL,neg=PREFIX,yes=TRUE,no=SUFFIX):
    for (l,a),(r,b) in itertools.product([(s,True) for s in pos]+[(s,False) for s in neg],
                                         [(s,True) for s in yes]+[(s,False) for s in no]):
        yield l,r,a and b

def bench(rows,judges=None):
    judges=judges or {'factor':decide}
    results={}
    with tempfile.TemporaryDirectory() as folder:
        for mode in ['bilateral','intersect','provisional']:
            path=Path(folder)/mode
            db=Store(path,mode)
            probes=[]
            for j,(prefix,suffix,valid) in enumerate(rows):
                k='tea'+str(j)
                a='Ada' if j%2 else 'Ben'
                prior=db.add(a,1,'initial','I hate '+k)
                latest=db.add(a,5,'claim',prefix+'I love '+k+suffix)
                late=db.add(a,3,'late','I dislike '+k)
                db.add('Ben' if a=='Ada' else 'Ada',6,'other','I like '+k)
                withdrawn=db.add(a,7,'withdraw','withdraw',latest)
                for stage,t,known,expected in [('online',5,latest,latest if valid else prior),
                      ('late',6,withdrawn,latest if valid else late),('history',4,withdrawn,late),
                      ('withdrawn',7,withdrawn,late)]:
                    probes.append((stage,a,k,t,known,expected,expected==latest,prior))
            db.db.close()
            db=Store(path,mode)
            for stage,a,k,t,known,g,new,prior in probes:
                answers={}
                if mode=='provisional':
                    events=db.evidence(a,k,t,known)
                    for name,fn in judges.items():answers[name]=resolve(events,fn)
                    if stage in ('online','late'):
                        answers['prior']=('D',2,(prior if stage=='online' else prior+2,))
                    answers['abstain']=('U',0,())
                else:
                    tier,b,i=db.read(a,k,t,known)
                    answers[mode]=(tier,b,(i,))
                for name,(tier,b,ids) in answers.items():
                    d=results.setdefault(stage,{}).setdefault(name,Counter())
                    if tier=='D':
                        d[('new' if new else 'old')+('_hit' if (ids[0],b)==(g,1 if new else 2) else '_wrong')]+=1
                    else:
                        d['new_'+tier if new else 'old_'+tier]+=1
                        if tier=='C':
                            assert len(ids)==2 and ids[0]!=ids[1] and g in ids
            db.db.close()
    return results
if __name__=='__main__':print(json.dumps(bench(list(cases()))))

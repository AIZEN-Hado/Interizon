"""Bounded evidence selection for time-ordered possession chains."""
import json,random,sqlite3,tempfile
from collections import Counter
from pathlib import Path
from answers114 import answer,select,journal,BUDGET
from parser115 import expanded

SEEDS=(11617,11633,11657,11681)

def chain(db,q):
    _,actor,target,time,known=q
    path=[]
    last=(-1,0)
    while len(path)<=BUDGET:
        row=db.execute("""select * from log indexed by outgoing
             where kind='give' and a=? and k=? and t<=? and id<=?
             and (t,id)>(?,?) order by t,id limit 1""",
             (actor,target,time,known,*last)).fetchone()
        if row is None:
            return path
        path.append(row)
        actor=row[6]
        last=(row[1],row[0])
    return []

def cases(seed):
    rng=random.Random(seed)
    for i in range(90):
        depth=rng.choice((2,3,4,5))
        count=rng.randrange(12,50)
        peers=[chr(97+j)+str(i)+str(seed) for j in range(depth+1)]
        target=f'medal{i}'
        actual=[]
        for j in range(depth):
            a,b=peers[j:j+2]
            actual.append((j+1,f'The {target} was given to {b} by {a}.',('give',a,target,b)))
        distract=[]
        for j in range(count):
            a,b=f'side{j}',f'other{j}'
            distract.append((rng.randrange(1,9),f'{a} gave {target} to {b}.',('give',a,target,b)))
        events=[(is_true,j,event) for is_true,rows in ((True,actual),(False,distract))
                for j,event in enumerate(rows)]
        rng.shuffle(events)
        truth={j+1:i+1 for i,(active,j,event) in enumerate(events) if active}
        mode=rng.choice(('bounded','bounded','historical','unknown'))
        known=len(events)
        cutoff=9
        actor=peers[0]
        if mode=='historical':
            known=rng.randrange(1,len(events)+1)
            cutoff=rng.randrange(1,9)
        if mode=='unknown':
            actor='missing'
        ids=[]
        if mode!='unknown':
            for j,(_,_,_) in enumerate(actual,1):
                if j>cutoff or truth[j]>known:
                    break
                ids.append(truth[j])
        gold=peers[len(ids)] if ids else 'unknown'
        group='unknown' if not ids else 'over_budget' if len(ids)>BUDGET else 'within_budget'
        yield [e for _,_,e in events],('give',actor,target,cutoff,known),gold,sorted(ids),group

def run():
    scores={m:{} for m in ('indexed','bm25','recency','chain')}
    with tempfile.TemporaryDirectory() as d:
        for seed in SEEDS:
            for i,(events,q,gold,refs,group) in enumerate(cases(seed)):
                path=Path(d)/f'{seed}-{i}'
                journal(path,events,parser=expanded)
                db=sqlite3.connect(path)
                db.execute('create index outgoing on log(kind,a,k,t,id)')
                all_visible=db.execute('select * from log where t<=? and id<=?',q[-2:]).fetchall()
                assert all(r[3]=='give' for r in all_visible)
                for method in scores:
                    chosen=chain(db,q) if method=='chain' else select(all_visible,q,method)
                    assert len(chosen)<=BUDGET
                    actual,evidence=answer(chosen,q)
                    row=scores[method].setdefault(group,Counter())
                    row.update(n=1,answer=actual==gold,evidence=evidence==refs,
                               abstained=actual=='unknown',
                               unsupported=gold=='unknown' and actual!='unknown')
                db.close()
    return scores
if __name__=='__main__':
    print(json.dumps(run(),indent=2))

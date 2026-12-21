"""Correction-aware outgoing index with explicit same-time ambiguity."""
import json,random,sqlite3,tempfile
from collections import Counter
from pathlib import Path
from answers114 import answer,journal,BUDGET
from parser115 import expanded
from path116 import chain

SEEDS=(11701,11717,11731,11759)

def guarded(db,q):
    _,actor,target,t,known=q
    changes={r[6]:r for r in db.execute(
        "select * from log where kind='retract' and t<=? and id<=? order by t,id",(t,known))}
    path=[]
    first_time=-1
    used=set()
    while len(path)<=BUDGET:
        options=db.execute("""select * from log indexed by outgoing
          where kind='give' and a=? and k=? and t<=? and id<=? and t>?
          order by t,id""",(actor,target,t,known,first_time)).fetchall()
        visible=[r for r in options if r[0] not in changes]
        if not visible:
            break
        row=visible[0]
        earliest=row[1]
        if len({x[6] for x in visible if x[1]==earliest})>1:
            return [],'unknown'
        for r in options:
            if r[1]<=earliest and r[0] in changes and changes[r[0]][0] not in used:
                path.append(changes[r[0]])
                used.add(changes[r[0]][0])
        path.append(row)
        first_time=earliest
        actor=row[6]
    return (path,None) if len(path)<=BUDGET else ([], 'unknown')

def cases(seed):
    rng=random.Random(seed)
    for i in range(36):
        names=[letter+str(seed)+str(i) for letter in 'abcde']
        a,b,c,d,e=names
        target=f'cup{i}'
        events=[]
        def add(t,txt,m):
            events.append((t,txt,m))
            return len(events)
        # The two competing reports arrive in random order.
        r=rng.choice((b,c))
        other=c if r==b else b
        left=add(2,f'{a} gave {target} to {r}.',('give',a,target,r))
        right=add(2,f'{a} gave {target} to {other}.',('give',a,target,other))
        keeper=right if r==c else left
        revoked=left if r==c else right
        onward=add(3,f'{b} gave {target} to {d}.',('give',b,target,d))
        corrected=add(5,f'Strike report {revoked}.',('retract','','',revoked))
        loop=add(7,f'{d} gave {target} to {a}.',('give',d,target,a))
        for t,known,gold,refs,group in [
            (4,onward,'unknown',[],'conflict'),
            (9,onward,'unknown',[],'ingestion_cutoff'),
            (4,corrected,'unknown',[],'effective_cutoff'),
            (6,corrected,d,[keeper,onward,corrected],'corrected'),
            (9,loop,a,[keeper,onward,corrected,loop],'revisited')]:
            yield events,('give',a,target,t,known),gold,sorted(refs),group

def run():
    output={'plain':{},'guarded':{}}
    with tempfile.TemporaryDirectory() as folder:
        for s in SEEDS:
            for j,(events,q,gold,refs,kind) in enumerate(cases(s)):
                path=Path(folder)/f'{s}-{j}'
                journal(path,events,parser=expanded)
                db=sqlite3.connect(path)
                db.execute('create index outgoing on log(kind,a,k,t,id)')
                for name in output:
                    picked,forced=(chain(db,q),None) if name=='plain' else guarded(db,q)
                    got,visible=answer(picked,q)
                    if forced:
                        got,visible=forced,[]
                    if name=='guarded' and got!='unknown':
                        visible=sorted(set(visible)|{r[0] for r in picked if r[3]=='retract'})
                    scores=output[name].setdefault(kind,Counter())
                    scores.update(n=1,answer=got==gold,evidence=visible==refs,
                                  unsupported=gold=='unknown' and got!='unknown')
                db.close()
    return output

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

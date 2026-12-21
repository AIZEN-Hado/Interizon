"""Shared exact reader for archived, authored as-of question sets."""
import json
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path
from math import log

BUDGET=4
WORD=r"[a-z][\w-]*"
PATTERNS=(
    (rf"({WORD}) (likes|dislikes|hates) ({WORD})",lambda m:("pref",m[1],m[3],
                    "yes" if m[2]=="likes" else "no")),
    (rf"({WORD}) gave ({WORD}) to ({WORD})",lambda m:("give",m[1],m[2],m[3])),
    (r"withdraw report (\d+)",lambda m:("retract","","",int(m[1]))),
)
def normalize(s):
    return re.findall(r"\w+",s.casefold())

def parse(text):
    text=text.casefold().strip().rstrip(".!")
    for pattern,convert in PATTERNS:
        match=re.fullmatch(pattern,text)
        if match:
            return convert(match)
    return None

def select(rows, question, mode):
    kind,a,k,t,known=question
    target=[normalize(body) for _,_,body,_,_,_,_ in rows]
    terms={a,k} if kind=="pref" else {k,"gave","to"}
    avg=sum(map(len,target))/max(1,len(rows))
    keys=[k for _,_,_,_,_,k,_ in rows]
    if mode in ('indexed','oracle'):
        eligible=[r for r in rows if (r[3]==kind and r[5]==k and (kind!='pref' or r[4]==a))]
        if eligible:
            ids={r[0] for r in eligible}
            eligible+= [r for r in rows if r[3]=='retract' and r[6] in ids]
        return sorted(eligible,key=lambda r:(r[1],r[0]),reverse=True)[:BUDGET]
    if mode=='recency':
        return sorted(rows,key=lambda r:(r[1],r[0]),reverse=True)[:BUDGET]
    def score(i):
        words=target[i]
        if mode=='token':
            return len(set(words)&terms)
        length=1.2*(.25+.75*len(words)/max(avg,1))
        return sum(log((len(rows)+1)/(sum(term in d for d in target)+.5))
                   *2.2*words.count(term)/(words.count(term)+length)
                   for term in terms if term in words)
    indexes=sorted(range(len(rows)),key=lambda i:(score(i),rows[i][1],rows[i][0]),reverse=True)
    return [rows[i] for i in indexes[:BUDGET]]

def answer(rows,question):
    kind,actor,target,_,_=question
    revoked={r[6] for r in rows if r[3]=='retract'}
    items=sorted([r for r in rows if r[0] not in revoked and r[3]==kind and r[5]==target
                  and (kind!='pref' or r[4]==actor)],key=lambda r:(r[1],r[0]),reverse=True)
    if not items:
        return 'unknown',sorted(r[0] for r in rows if r[3]=='retract' and
                                any(q[0]==r[6] and q[3]==kind and q[5]==target and
                                    (kind!='pref' or q[4]==actor) for q in rows))
    if kind=='pref':
        states={r[6] for r in items if r[1]==items[0][1]}
        support=[r[0] for r in items if r[1]==items[0][1]]
        support.extend(r[0] for r in rows if r[3]=='retract' and
                       any(x[0]==r[6] and x[3]==kind and x[4]==actor and x[5]==target
                           and x[1]>=items[0][1] for x in rows))
        return (next(iter(states)) if len(states)==1 else 'conflict'),sorted(support)
    edges=list(reversed(items))
    path=[]
    current=actor
    for item in edges:
        if item[4]==current:
            path.append(item[0])
            current=item[6]
    return (current,sorted(path)) if path else ('unknown',[])

def journal(path,events,oracle=False,parser=parse):
    db=sqlite3.connect(path)
    db.execute("""create table if not exists log(
        id integer primary key, t integer, body text, kind text,
        a text, k text, b)""")
    if events:
        db.executemany("insert into log values(?,?,?,?,?,?,?)",
          [(i,t,text,*(meta if oracle else parser(text) or ('','','',None)))
           for i,(t,text,meta) in enumerate(events,1)])
        db.commit()
    db.close()

def run(data,parser=parse):
    methods=('indexed','token','bm25','recency','oracle')
    metrics={m:{} for m in methods}
    details={}
    with tempfile.TemporaryDirectory() as folder:
        for i,case in enumerate(data):
            for m in methods:
                path=Path(folder)/f'{i}-{m}.db'
                journal(path,case['events'],m=='oracle',parser)
                db=sqlite3.connect(path)
                for j,(group,q,want,refs) in enumerate(case['questions']):
                    rows=db.execute('select * from log where t<=? and id<=? order by id',q[-2:]).fetchall()
                    chosen=select(rows,q,m)
                    got,evidence=answer(chosen,q)
                    row=metrics[m].setdefault(group,Counter(n=0,answer=0,evidence=0,
                                              exact=0,unknown=0,unsupported=0))
                    row.update(n=1,answer=got==want,evidence=evidence==sorted(refs),
                        exact=got==want and evidence==sorted(refs),unknown=want=='unknown',
                        unsupported=want=='unknown' and got!='unknown')
                    if got!=want or evidence!=sorted(refs):
                        details.setdefault(m,[]).append([i,j,got,evidence,[r[0] for r in chosen]])
                db.close()
    return dict(metrics=metrics,errors=details)

if __name__=='__main__':
    print(json.dumps(run(json.loads(Path(sys.argv[1]).read_text())),indent=2))

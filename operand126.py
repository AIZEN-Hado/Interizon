"""Retrieve separate sides under a shared total context limit."""
import json,re,sys
from collections import Counter
from pathlib import Path
from dates124 import date,typed,sorted_cases,judged,options,propose
from long120 import candidates,CAP
from relative125 import relative

def select(case,query,dates,method):
    if method=='whole':
        pool=candidates(case)
        mx=max((r[4] for r in pool),default=0)
        span=max(1,(max(dates.values())-min(dates.values())).total_seconds())
        earliest=min(dates.values())
        return [(r[0],r[3]) for r in sorted(pool,key=lambda r:
               (r[4]+.15*mx*(r[1]-earliest).total_seconds()/span,r[1],r[2]),reverse=True)[:CAP]]
    caches=[]
    for item in query[1:]:
        pool=candidates(case,item)
        if method=='dated':
            mx=max((r[4] for r in pool),default=0)
            score=lambda r:(r[4]+.15*mx*bool(relative(r[3],dates[r[0]].date()))
                            *(r[3].startswith('user:')),r[1],r[2])
        else:
            score=lambda r:(r[4],r[1],r[2])
        caches.append(iter(sorted(pool,key=score,reverse=True)))
    found={}
    for i in range(CAP):
        row=next((r for r in caches[i%2] if r[0] not in found),None)
        if row:
            found[row[0]]=row[3]
    return list(found.items())

def coverage(query,docs,dates):
    observed=set()
    named=set()
    for sid,text in docs:
        if not text.startswith('user:'):continue
        for clause in re.split(r'[.!?]\s+',text):
            a,b=options(query[1:],clause)
            if a==b or max(a,b)<.49:continue
            option=int(b>a)
            named.add(option)
            if len(relative(clause,dates[sid].date()))==1:
                observed.add(option)
    return dict(both_names=len(named)==2,both_dates=len(observed)==2)

def run(data):
    metrics={}
    for case in sorted_cases(data,184,500):
        q=typed(case['question'])
        if not q:continue
        dates={s:date(t) for s,t in zip(case['haystack_session_ids'],case['haystack_dates'],strict=True)
               if date(t)<=date(case['question_date'])}
        for method in ('whole','operand','dated'):
            docs=select(case,q,dates,method)
            assert len(docs)<=CAP and len(set(s for s,_ in docs))==len(docs)
            response=propose(q,docs,dates,extract=relative)
            result=judged(case,q,response)
            out=metrics.setdefault(method,Counter())
            out.update(n=1, **coverage(q,docs,dates),**result,
                       unsupported=result['emitted'] and not result['turn_support'],
                       answerable_exact=result['correct'] and not result['unknown'])
    return metrics

if __name__=='__main__':
    print(json.dumps(run(json.loads(Path(sys.argv[1]).read_text())),indent=2))

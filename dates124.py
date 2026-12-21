"""Order explicitly dated evidence for binary-choice questions."""
import calendar
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date as day
from pathlib import Path

from ceiling122 import pick
from graph123 import rankcase
from long120 import Dense, candidates, date, terms

MONTH={calendar.month_name[i].casefold():i for i in range(1,13)}
MONTH.update({calendar.month_abbr[i].casefold():i for i in range(1,13)})
NAME='|'.join(sorted(MONTH,key=len,reverse=True))
STOP=set('a an the their narrator first earlier last later most recently recent my your and then i did event'.split())

def typed(question):
    q=question.strip().removesuffix('?')
    match=re.fullmatch(r'(which .+?)\s*[, :]\s*([^,]+?)\s+or\s+([^,]+)',q,re.I)
    if not match:
        return None
    intent=match[1].casefold()
    before=bool(re.search(r'\b(first|earlier)\b',intent))
    after=bool(re.search(r'\b(last|later|most recently)\b',intent))
    if before==after or len(match[2].split())>14 or len(match[3].split())>14:
        return None
    return ('first' if before else 'last',match[2].strip(),match[3].strip())

def key(s):
    return set(terms(s))-STOP

def options(pair,s):
    v=key(s)
    return [len(key(o)&v)/max(1,len(key(o))) for o in pair]

def ordinal(y,m,d):
    try:
        return day(y,m,d).toordinal()
    except ValueError:
        return None

def dated(s,anchor):
    """Return date intervals from explicit mentions in a single clause."""
    ranges=set()
    def add(y,m,d,upper=None):
        a=ordinal(y,m,d)
        b=ordinal(y,m,upper or d)
        if a is not None and b is not None and b<=anchor.toordinal():
            ranges.add((a,b))
    for a in re.finditer(r'\b(20\d\d)-(\d\d)-(\d\d)\b',s):
        add(*map(int,a.groups()))
    for a in re.finditer(rf'\b({NAME})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(20\d\d))?\b',s,re.I):
        m,d=MONTH[a[1].casefold()],int(a[2])
        y=int(a[3]) if a[3] else anchor.year-int((m,d)>(anchor.month,anchor.day))
        add(y,m,d)
    for a in re.finditer(r'\bon (\d{1,2})/(\d{1,2})(?:/(20\d\d))?\b',s,re.I):
        m,d=int(a[1]),int(a[2])
        y=int(a[3]) if a[3] else anchor.year-int((m,d)>(anchor.month,anchor.day))
        add(y,m,d)
    for a in re.finditer(rf'\b(early|mid|late)[ -]({NAME})\b',s,re.I):
        m=MONTH[a[2].casefold()]
        y=anchor.year-int(m>anchor.month)
        lo,hi={'early':(1,10),'mid':(11,20),'late':(21,calendar.monthrange(y,m)[1])}[a[1].casefold()]
        add(y,m,lo,hi)
    return ranges

def propose(pair,windows,dates,*,mode='source',extract=dated):
    direction,*choices=pair
    slots=[[],[]]
    for sid,text in windows:
        if not text.startswith('user:'):
            continue
        anchor=dates[sid].date()
        for clause in re.split(r'[.!?]\s+',text):
            a,b=options(choices,clause)
            match=int(b>a)
            if a==b or max(a,b)<.49:
                continue
            values={(anchor.toordinal(),)*2} if mode=='session' else extract(clause,anchor)
            if len(values)==1:
                slots[match].append((max(a,b),values.pop(),sid,clause))
    if any(not s for s in slots):
        return None
    selected=[]
    for s in slots:
        relevance=max(x[0] for x in s)
        top=[x for x in s if x[0]==relevance]
        if len({x[1] for x in top})>1:
            return None
        selected.append(top[0])
    a,b=(x[1] for x in selected)
    if a[1]<b[0]:
        index=int(direction=='last')
    elif b[1]<a[0]:
        index=int(direction=='first')
    else:
        return None
    return index,[(x[2],x[3]) for x in selected]

def judged(case,query,response):
    unknown=case['question_id'].endswith('_abs')
    scores=options(query[1:],str(case['answer']))
    official=None if unknown or not max(scores) or scores[0]==scores[1] else int(scores[1]>scores[0])
    base=dict(unknown=unknown,answer_mappable=official is not None,emitted=response is not None,
              correct=response is None and unknown,session_support=False,turn_support=False)
    if response is None:
        return base
    slot,refs=response
    gold={sid for sid in case['answer_session_ids']}
    marked={sid:[turn['content'] for turn in turns if turn.get('has_answer')]
            for sid,turns in zip(case['haystack_session_ids'],case['haystack_sessions'],strict=True)}
    base.update(correct=official is not None and slot==official,
                session_support=all(sid in gold for sid,_ in refs),
                turn_support=all(any(' '.join(terms(text.removeprefix('user:'))) in ' '.join(terms(t))
                                     for t in marked[sid]) for sid,text in refs))
    return base

def sorted_cases(data,start,stop):
    return sorted(data,key=lambda r:hashlib.sha256(('branch120:'+r['question_id']).encode()).digest())[start:stop]

def run(data,model,*,start=184,stop=344,extract=dated):
    rows=[]
    selected=sorted_cases(data,start,stop)
    for case in selected:
        query=typed(case['question'])
        if not query:
            continue
        dates={sid:date(t) for sid,t in zip(case['haystack_session_ids'],case['haystack_dates'],strict=True)}
        passages={p[0]:p[3] for p in candidates(case)}
        ids=rankcase(case,model)
        found={k:[(sid,passages[sid]) for sid in ids[k]] for k in ('temporal','dense','rrf')}
        found['oracle']=pick(case)
        methods={}
        for method,docs in found.items():
            for mode in ('session','source'):
                emitted=propose(query,docs,dates,mode=mode,extract=extract)
                methods[method+'_'+mode]=judged(case,query,emitted)
        rows.append(dict(id=case['question_id'],metrics=methods))
    result={}
    for row in rows:
        for method,points in row['metrics'].items():
            out=result.setdefault(method,Counter())
            out.update(points)
            out['answered_unknown']+=points['unknown'] and points['emitted']
            out['answerable_exact']+=points['correct'] and not points['unknown']
    return dict(total=len(selected),typed=len(rows),metrics=result,rows=rows)

if __name__=='__main__':
    dataset=json.loads(Path(sys.argv[1]).read_text())
    if '--dev' in sys.argv:
        print(json.dumps(run(dataset,Dense(sys.argv[2]),start=0,stop=24),indent=2))
    else:
        print(json.dumps(run(dataset,Dense(sys.argv[2])),indent=2))

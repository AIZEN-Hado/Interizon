"""Decode volunteer codes and compare yes/no checks with open questions.

study202.py CODES.txt   one or more results codes, in any surrounding text
"""
from base64 import b64decode
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

import numpy as np

from readback199 import UNITS,clock,wilson

# (true time, wrong time, true count, wrong count) in study/index.html order.
PLANS=[('7:30 pm','7:00 pm',4,5),('6:20 pm','6:50 pm',3,2),('5:15 am','5:45 am',2,3),('1:00 pm','2:00 pm',6,5),
       ('8:10 pm','8:40 pm',5,6),('10:30 am','11:00 am',2,4),('11:45 am','11:15 am',4,3),('9:00 pm','8:00 pm',3,4)]
NO=re.compile(r"\b(no|nope|nah|not|wrong|incorrect|isn'?t|actually|wasn'?t|change)\b",re.I)

STRONG=re.compile(r"\b\d{1,2}(?::[0-5]\d\s*(?:[ap]\.?m\b\.?)?|\s*[ap]\.?m\b\.?)",re.I)

def times(text):
    """Prefer unmistakable times, so 'four at 7:30' is not also read as 4:00."""
    clear=STRONG.findall(text)
    return set().union(*map(clock,clear)) if clear else clock(text)

def counts(text):
    text=STRONG.sub(' ',text.lower())
    return {int(x) for x in re.findall(r'\b\d{1,2}\b',text)}|{n for w,n in UNITS.items() if re.search(rf'\b{w}\b',text)}

def decode(text):
    people={}
    for code in re.findall(r'BL202\.([A-Za-z0-9+/=]+)',text):
        try:
            d=json.loads(b64decode(code))
        except ValueError:
            continue
        if d.get('v')==1 and len(d['r'])==8:
            people.setdefault(d['id'],d['r'])
    return people

def judge(row):
    plan,form,held,kind,reply,_,first=row
    t0,t1,n0,n1=PLANS[plan]
    read=times if kind=='t' else counts
    truth,wrong=(next(iter(clock(t0))),next(iter(clock(t1)))) if kind=='t' else (n0,n1)
    if truth not in read(first):
        return None             # the request itself did not state the planned value
    said=read(reply)
    value=truth if held=='r' else wrong
    if form=='c':
        accepted=not NO.search(re.sub(r'\bno (problem|worries)\b','',reply,flags=re.I)) and not said-{value}
        return dict(form='confirm',held=held,stored=accepted,open_right=None)
    return dict(form='open',held=held,stored=said=={value},open_right=said=={truth})

def analyse(people):
    rows=[(who,j) for who,r in people.items() for j in map(judge,r) if j]
    pick=lambda form,held:[(w,j) for w,j in rows if j['form']==form and j['held']==held]
    rate=lambda x,key='stored':wilson(sum(j[key] for _,j in x),len(x))
    ids=sorted(people)
    cell=defaultdict(lambda:[0,0])
    for w,j in rows:
        if j['held']=='w':
            cell[w,j['form']][0]+=j['stored']
            cell[w,j['form']][1]+=1
    def gap(sample):
        a=[sum(cell[w,f][k] for w in sample) for f in ('confirm','open') for k in (0,1)]
        return a[0]/a[1]-a[2]/a[3] if a[1] and a[3] else np.nan
    rng=np.random.default_rng(20201)
    draws=[gap([ids[i] for i in rng.integers(0,len(ids),len(ids))]) for _ in range(2000)] if ids else [np.nan]
    return dict(people=len(people),answers=len(rows),excluded=8*len(people)-len(rows),
                wrong_value_stored=dict(confirm=rate(pick('confirm','w')),agree=rate(pick('open','w'))),
                right_value_stored=dict(confirm=rate(pick('confirm','r')),agree=rate(pick('open','r'))),
                open_answer_correct=rate([x for x in rows if x[1]['form']=='open'],'open_right'),
                wrong_stored_confirm_minus_agree=[round(float(x),4) for x in (gap(ids),*np.nanquantile(draws,(.025,.975)))])

if __name__=='__main__':
    people=decode(Path(sys.argv[1]).read_text())
    print(json.dumps(analyse(people),indent=1))
    print('\nReplies to wrong yes/no checks, to read by eye:')
    for r in people.values():
        for row in r:
            if row[1]=='c' and row[2]=='w' and (j:=judge(row)):
                print('  stored ' if j['stored'] else '  caught ',repr(row[4]))

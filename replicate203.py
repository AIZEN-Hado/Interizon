"""Repeat the 199 read-back audit on real answers it did not look at.

numbers  times and counts in Taskmaster-2, an unused corpus of real calls
choices  sizes, ride types, milk, crust, seating and days in Taskmaster-1,
         using the 199 split; 199 examined only times and counts


audit   mismatches with the caller's reply withheld, for blind judging
reveal  replies for the cases judged to be slips
score   rates with Wilson intervals
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import readback199
from readback199 import cases,score,turns,wilson

DOMAINS=('flights','food-ordering','hotels','movies','restaurant-search')

CHOICES={
 'size':{'small':r'small|tall','medium':r'medium|grande','large':r'large|venti'},
 'type.ride':{'pool':r'pool|shared?|line','xl':r'xl|x l','regular':r'uber ?x|regular|standard|economy|basic','premium':r'black|select|lux|premier|comfort'},
 'type.milk':{'whole':'whole','skim':r'skim(med)?|non[- ]?fat|fat[- ]free','2%':r'2 ?%|2 percent|two percent','almond':'almond','soy':'soy','coconut':'coconut','oat':'oat'},
 'type.crust':{'thin':'thin','thick':'thick','pan':r'pan|deep dish','stuffed':'stuffed','gluten free':r'gluten[- ]free','hand tossed':r'hand[- ]tossed'},
 'type.seating':{'inside':r'indoors?|inside','outside':r'outdoors?|outside|patio'},
 'date':{d:d for d in 'monday tuesday wednesday thursday friday saturday sunday tomorrow'.split()}|{'today':'today|tonight'}}

def choice(slot,text):
    for name,options in CHOICES.items():
        if slot==name or slot.startswith(name+'.'):
            found={k for k,p in options.items() if re.search(rf'(?<![a-z])(?:{p})(?![a-z])',text.lower())}
            return next(iter(found)) if len(found)==1 else None
    return None

def split(ident):
    return 'design' if int(sha256(('203:'+ident).encode()).hexdigest(),16)%10<3 else 'test'

def load(folder,part):
    out=[]
    if Path(folder).is_file():
        for d in json.loads(Path(folder).read_text()):
            if readback199.split(d['conversation_id'])==part:
                T=turns(d)
                for t in T:
                    t['marks']=[(k,x,choice(k,x)) for k,x,_ in t['marks']]
                out.append((d['conversation_id'],T))
        return out
    for name in DOMAINS:
        for d in json.loads((Path(folder)/f'{name}.json').read_text()):
            if split(d['conversation_id'])==part:
                out.append((d['conversation_id'],turns(d)))
    return out

def show(T,first,last,width):
    for t in T[first:last]:
        print('  ',t['who'][0],t['text'].replace('\n',' ')[-width:])

def pooled(*paths):
    """Sum counts over score outputs. Corpora are disjoint in what they examine."""
    c={}
    for p in paths:
        for k,v in json.loads(Path(p).read_text())['counts'].items():
            c[k]=c.get(k,0)+v
    return dict(counts=c,caught_next=wilson(c['caught_next'],c['slips']),
                false_dispute=wilson(c['false_dispute'],c['correct']))

if __name__=='__main__':
    mode,folder,part=sys.argv[1:4]
    data=load(folder,part)
    if mode=='audit':
        for n,(key,T,r) in enumerate(cases(data)):
            print(f"\n#{n} {key} user={r['user']} agent={r['agent']}")
            show(T,max(0,r['said']-1),r['turn']+1,330)
    else:
        judged=json.loads(Path(sys.argv[4]).read_text())
        if mode=='reveal':
            for n,(key,T,r) in enumerate(cases(data)):
                if judged[key]['slip']:
                    print(f"\n#{n} {key} user={r['user']} agent={r['agent']}")
                    show(T,r['turn']+1,r['turn']+5,260)
        else:
            out=dict(split=part,calls=len(data),data={p.stem:sha256(p.read_bytes()).hexdigest()
                     for p in ([Path(folder)] if Path(folder).is_file() else [Path(folder)/f'{n}.json' for n in DOMAINS])})
            print(json.dumps(out|{k:v for k,v in score(data,judged).items() if k!='by_kind'},indent=1))

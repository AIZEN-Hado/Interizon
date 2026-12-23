"""Remove annotated user values: read them from raw text, then repeat 196.

The agent's own proposals and requests stay structured, since an agent knows
what it said. Everything about the user now comes from the typed message.
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression

from grounding195 import ARMS,compare,digest,evaluate,keyword,load,norm,summary,training
from transfer196 import (SlotAdmit,TRACKED,WORDS,ask_table,canon,canonical,convert,corrected,logit,relabel,venue)

HINT={'parking':('parking','park'),'internet':('internet','wifi','wi-fi')}
CUT=.5

def words(text):
    text=norm(text).replace('center','centre').replace('guest house','guesthouse').replace("'",'').replace('wi-fi','wifi')
    return [WORDS.get(w,re.sub(r'^0(\d:\d\d)$',r'\1',w)) for w in re.findall(r'\d{1,2}:\d\d|[a-z]+|\d+|[?]',text)]

def requested(d,acts):
    out=defaultdict(set)
    for t,turn in enumerate(d['turns']):
        if turn['speaker']=='SYSTEM':
            for name,pairs in acts[turn['turn_id']]['dialog_act'].items():
                domain,kind=name.split('-',1)
                if kind=='Request':
                    out[t]|={f'{domain.lower()}-{slot}' for slot,_ in pairs}
    return out

class Reader:
    """Score every (slot, value) whose surface form occurs in the message."""
    def __init__(self,train):
        count=Counter((v,k) for d in train for s in d['steps'] if s['kind']=='user'
                      for k,vals in s['stated'].items() for v in vals)
        self.lexicon=defaultdict(set)
        for (v,k),n in count.items():
            if n>=2 or k.endswith('-name'):
                self.lexicon[' '.join(words(v))].add((k,v))
        self.hash=FeatureHasher(2**20,input_type='dict')
        self.model=LogisticRegression(C=1,solver='liblinear')
        X=[]
        y=[]
        for d in train:
            for step,last in self.context(d):
                for slot,value,f in self.candidates(step,last,d):
                    X.append(f)
                    y.append(value in step['stated'].get(slot,()))
        self.examples=len(y)
        self.model.fit(self.hash.transform(X),y)

    @staticmethod
    def context(d):
        last={}
        for step in d['steps']:
            if step['kind']=='system':
                last[step['service']]=step
            else:
                yield step,last.get(step['service'])

    def candidates(self,step,last,d):
        w=words(step['text'])
        service=step['service']
        asks=d['requests'].get(step['turn']-1,set())
        offers={k:v for _,k,v in last['offers']} if last and last['turn']==step['turn']-1 else {}
        spans=defaultdict(list)
        for i in range(len(w)):
            for j in range(i+1,min(i+8,len(w))+1):
                for slot,value in sorted(self.lexicon.get(' '.join(w[i:j]),())):
                    if slot.startswith(service+'-'):
                        spans[slot,value].append((i,j))
            if re.fullmatch(r'\d{1,2}:\d\d',w[i]):
                for part in ('leaveat','arriveby','booktime'):
                    if f'{service}-{part}' in TRACKED:
                        spans[f'{service}-{part}',canon(w[i])].append((i,i+1))
        for part,cues in HINT.items():
            slot=f'{service}-{part}'
            if slot in TRACKED:
                for i,x in enumerate(w):
                    if x in cues:
                        spans[slot,'yes'].append((i,i+1))
        for slot in sorted(asks):
            if slot in TRACKED and slot.startswith(service+'-'):
                spans[slot,'dontcare'].append((0,0))
                if slot.split('-')[1] in HINT:
                    spans[slot,'yes'].append((0,0))
        domains={x.split('-')[0] for x in asks}|({service} if offers else set())
        for (slot,value),places in spans.items():
            i,j=max(places,key=lambda p:p[1]-p[0])
            part=slot.split('-')[1]
            f={f'part={part}':1,f'slot={slot}':1,f'asked={slot in asks}':1,f'askedpart={part}|{slot in asks}':1,
               f'live={service in domains}|{bool(domains)}':1,f'width={min(j-i,4)}':1,
               f'offered={bool(offers.get(slot,frozenset())&{value})}':1,f'rivals={min(len(spans),6)}':1,
               f'named={service in w or service+"s" in w}':1,f'dontcare={value=="dontcare"}':1}
            for x in w:
                f[f'{part}|w={x}']=1
                f[f'{service}|w={x}']=1
            for k in range(1,5):
                a=w[i-k] if i-k>=0 else '<s>'
                b=w[j+k-1] if j+k-1<len(w) else '</s>'
                f[f'{part}|l{k}={a}']=1
                f[f'{part}|r{k}={b}']=1
                f[f'{part}|near={a}']=1
            if value=='dontcare' or part in HINT:
                for a,b in zip(['<s>']+w,w+['</s>']):
                    f[f'{value}|{part}|{a}_{b}']=1
            yield slot,value,f

    def read(self,dialogues):
        """Replace annotated user values with predicted ones."""
        out=[]
        for d in dialogues:
            jobs=[]
            for step,last in self.context(d):
                jobs += [(step['turn'],step['service'],slot,value,f) for slot,value,f in self.candidates(step,last,d)]
            p=self.model.predict_proba(self.hash.transform([x[-1] for x in jobs]))[:,1] if jobs else []
            best={}
            for (t,s,slot,value,_),v in zip(jobs,p):
                if v>CUT and v>best.get((t,s,slot),(0.,))[0]:
                    best[t,s,slot]=(float(v),value)
            steps=[]
            for step in d['steps']:
                if step['kind']=='user':
                    found={slot:frozenset((v,)) for (t,s,slot),(_,v) in best.items()
                           if t==step['turn'] and s==step['service']}
                    # The query set stays the annotated one plus anything invented.
                    step=dict(step,truth=step['stated'],stated=found,mentioned=step['mentioned']|found)
                steps.append(step)
            out.append(dict(d,steps=steps))
        return out

def quality(read):
    c=Counter()
    for d in read:
        for s in d['steps']:
            if s['kind']=='user':
                good=sum(bool(s['truth'].get(k,frozenset())&v) for k,v in s['stated'].items())
                c.update(right=good,found=len(s['stated']),true=len(s['truth']))
    return dict(c)|dict(precision=round(c['right']/c['found'],4),recall=round(c['right']/c['true'],4))

def dialogues(folder,acts,archive=None,split=None):
    states=corrected(archive,split) if archive else None
    out=[]
    for d in load(folder):
        a=acts[d['dialogue_id']]
        out.append(canonical(convert(relabel(d,states[d['dialogue_id']]) if states else d,a))|{'requests':requested(d,a)})
    return out

def run(root,split):
    root=Path(root)
    acts=json.loads((root/'dialog_acts.json').read_text())
    archive=root/'v24'/'m24.zip'
    train=dialogues(root/'train',acts)
    half=[Reader(train[i::2]) for i in (0,1)]
    # Cross-fit so admission learns from realistic reading errors.
    noisy=half[1].read(train[0::2])+half[0].read(train[1::2])
    reader=Reader(train)
    test=reader.read(dialogues(root/split,acts,archive,split))
    X,y=training(noisy,'full')
    models={'keyword':keyword,'venue':venue}|{m:SlotAdmit(m).fit(X,y) for m in ('proposal','reply','full')}
    models['combined']=lambda rows:1/(1+np.exp(-(logit(models['full'](rows))+logit(models['proposal'](rows)))/2))
    table=evaluate(test,models)
    asks=ask_table(test,models)
    table|={k:v[:,:-1] for k,v in asks.items()}
    out=summary(table)
    for k,v in asks.items():
        out[k]['questions_per_dialogue']=round(float(v[:,-1].mean()),3)
    floor,top=out['latest_user']['accuracy'],out['oracle']['accuracy']
    for v in out.values():
        v['gap_closed']=round((v['accuracy']-floor)/(top-floor),3)
    pairs=[('grounded','latest_user'),('grounded','latest_any'),('ask_proposal','latest_user'),('ask_proposal','ask_random'),
           ('ask_combined','ask_proposal'),('ask_proposal','ask_venue')]
    return dict(data=dict(train=digest(root/'train'),held=digest(root/split),states=sha256(archive.read_bytes()).hexdigest()),
                split=split,dialogues=len(test),n_fit=reader.examples,reading=quality(test),arms=out,
                contrasts={f'{a}-{b}:{c}':compare(table,a,b,c) for a,b in pairs for c in ('exact','false_memory')})

if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:3]),indent=1))

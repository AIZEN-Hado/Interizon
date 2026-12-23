"""Let the reader look up what the conversation already established.

"A taxi from the hotel to the restaurant" states two values without naming
either. Candidates now come from the message, from open wordings such as
"any price", and from values known in other domains of the same dialogue.
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from multiprocessing import Pool
from pathlib import Path
import re
import sys

import numpy as np
from scipy.sparse import vstack
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression

from endtoend197 import HINT,Reader,dialogues,words
from grounding195 import ARMS,FIELDS,digest,evaluate,summary,training
from transfer196 import ASK,TRACKED,SlotAdmit,ask_dialogue,canon

CUT=.5
OPEN=set('any anything anywhere anytime dont doesnt not no isnt matter care preference preferences either whatever whichever particular open important flexible'.split())
DENY=set('no not dont without wont doesnt neither'.split())
NOUNS={'hotel':'hotel guesthouse lodging stay room'.split(),
       'restaurant':'restaurant dinner lunch food eat dining table reservation booking'.split(),
       'attraction':'attraction museum college park theatre church cinema nightclub pool gallery architecture entertainment boat'.split(),
       'train':'train station'.split(),'taxi':'taxi cab'.split(),'hospital':['hospital'],'bus':['bus']}
PREPS=set('from to between and at leave leaving after before by'.split())
KIND={'name':'place','departure':'place','destination':'place','bookday':'day','day':'day','bookpeople':'people',
      'area':'area','pricerange':'pricerange','booktime':'time','arriveby':'time','leaveat':'time'}
IRREGULAR={'moderately':'moderate','cheaply':'cheap','churches':'church','galleries':'gallery','boats':'boat'}

def stem(w):
    if w in IRREGULAR:
        return IRREGULAR[w]
    w=re.sub(r'^(north|south|east|west)(ern|side)$',r'\1',w)
    return w[:-1] if len(w)>4 and w.endswith('s') and not w.endswith('ss') else w

def changes(d):
    """Values entering the annotated state at each user step."""
    state={}
    out={}
    for step in d['steps']:
        if step['kind']=='user':
            out[step['turn'],step['service']]={k:v for k,v in step['gold'].items() if state.get(k)!=v}
            state.update(step['gold'])
    return out

class MemoryReader:
    def __init__(self,train,forms,memory,first=None):
        self.forms=forms
        self.memory=memory
        self.first=first
        self.count=Counter((k,v) for d in train for s in d['steps'] if s['kind']=='user'
                           for k,vals in s['stated'].items() for v in vals)
        self.lexicon=defaultdict(set)
        for (k,v),n in self.count.items():
            if n>=2 or k.endswith('-name'):
                self.lexicon[self.key(words(v))].add((k,v))
        self.hash=FeatureHasher(2**21,input_type='dict')
        self.model=LogisticRegression(C=1,solver='liblinear')
        blocks=[]
        X=[]
        y=[]
        for d,known in zip(train,self.background(train)):
            new=changes(d)
            for step,last in Reader.context(d):
                target=new[step['turn'],step['service']]
                for slot,value,f in self.candidates(step,last,d,known[step['turn']]):
                    X.append(f)
                    y.append(value in step['stated'].get(slot,()) or value in target.get(slot,()))
            if len(X)>20000:
                blocks.append(self.hash.transform(X))
                X=[]
        blocks.append(self.hash.transform(X))
        self.examples=len(y)
        self.model.fit(vstack(blocks).tocsr(),y)

    def key(self,w):
        return ' '.join(map(stem,w) if self.forms else w)

    def background(self,data):
        """Strictly earlier values: the agent's own proposals and first-pass readings."""
        if not self.memory:
            return [defaultdict(dict) for _ in data]
        out=[]
        for d in self.first.read(data):
            known={}
            now={}
            waiting={}
            for step in d['steps']:
                if step['kind']=='user' and step['turn'] not in now:
                    known=known|waiting
                    waiting={}
                    now[step['turn']]=known
                if step['kind']=='system':
                    for _,slot,value in step['offers']:
                        waiting[slot]=(min(value),step['turn'],'agent')
                else:
                    for slot,value in step['stated'].items():
                        waiting[slot]=(min(value),step['turn'],'user')
            out.append(now)
        return out

    def candidates(self,step,last,d,known):
        w=words(step['text'])
        base=list(map(stem,w)) if self.forms else w
        service=step['service']
        asks={s for s in d['requests'].get(step['turn']-1,()) if s in TRACKED and s.startswith(service+'-')}
        asked_domains={s.split('-')[0] for s in d['requests'].get(step['turn']-1,())}
        offers={k:v for _,k,v in last['offers']} if last and last['turn']==step['turn']-1 else {}
        live=asked_domains|({service} if offers else set())
        spans=defaultdict(list)
        for i in range(len(w)):
            for j in range(i+1,min(i+8,len(w))+1):
                for slot,value in sorted(self.lexicon.get(' '.join(base[i:j]),())):
                    if slot.startswith(service+'-'):
                        spans[slot,value,'text'].append((i,j))
            if re.fullmatch(r'\d{1,2}:\d\d',w[i]):
                for part in ('leaveat','arriveby','booktime'):
                    if f'{service}-{part}' in TRACKED:
                        spans[f'{service}-{part}',canon(w[i]),'text'].append((i,i+1))
        for part,cues in HINT.items():
            slot=f'{service}-{part}'
            if slot in TRACKED:
                for i,x in enumerate(w):
                    if x in cues:
                        spans[slot,'yes','text'].append((i,i+1))
                        if self.forms and DENY&set(w):
                            spans[slot,'no','open'].append((i,i+1))
        for slot in sorted(asks):
            spans[slot,'dontcare','open'].append((0,0))
            if slot.split('-')[1] in HINT:
                spans[slot,'yes','text'].append((0,0))
                if self.forms:
                    spans[slot,'no','open'].append((0,0))
        if self.forms and OPEN&set(w):
            for slot in sorted(TRACKED):
                if slot.startswith(service+'-') and not re.search('name|book|departure|destination',slot):
                    spans[slot,'dontcare','open'].append((0,0))
        texts=len(spans)
        if self.memory:
            for slot in sorted(TRACKED):
                if slot.startswith(service+'-') and not slot.endswith('-name'):
                    for source,(value,turn,who) in sorted(known.items()):
                        if (not source.startswith(service+'-') and KIND.get(slot.split('-')[1],slot)==KIND.get(source.split('-')[1])
                                and value!='dontcare'):
                            spans[slot,value,f'memory:{source}:{who}:{turn}'].append((0,0))
        rank={s:i for i,s in enumerate(sorted({x.split(':')[1] for _,_,x in spans if x.startswith('memory')},
                                               key=lambda s:(-known[s][1],s)))}
        for (slot,value,kind),places in spans.items():
            i,j=max(places,key=lambda p:p[1]-p[0])
            part=slot.split('-')[1]
            group=kind.split(':')[0]
            f={f'part={part}':1,f'slot={slot}':1,f'asked={slot in asks}|{group}':1,f'askedpart={part}|{slot in asks}':1,
               f'live={service in live}|{bool(live)}':1,f'width={min(j-i,4)}':1,f'group={group}|{part}':1,
               f'offered={bool(offers.get(slot,frozenset())&{value})}':1,f'rivals={min(texts,6)}':1,
               f'named={service in w or service+"s" in w}':1,f'dontcare={value=="dontcare"}':1}
            if group=='memory':
                _,source,who,turn=kind.split(':')
                domain=source.split('-')[0]
                spot=[k for k,x in enumerate(base) if x in map(stem,NOUNS[domain])]
                hit=[k for k,x in enumerate(w) if x in words(value)]
                f|={f'src={source}|{part}':1,f'who={who}|{part}':1,f'rank={min(rank[source],3)}|{part}':1,
                    f'noun={bool(spot)}|{part}':1,f'gap={min((step["turn"]-int(turn))//2,4)}':1,
                    f'said={len(hit)>0}|{part}':1}
                for k in spot[:2]:
                    prep=next((x for x in reversed(w[:k]) if x in PREPS),'none')
                    f[f'{part}|{domain}|prep={prep}']=1
                    f[f'{part}|prep={prep}']=1
                for x in set(w):
                    f[f'mem|{part}|{x}']=1
                    f[f'mem|{part}|{domain}|{x}']=1
                for a,b in zip(w,w[1:]):
                    f[f'mem|{part}|{a}_{b}']=1
            else:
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

    def read(self,data):
        out=[]
        for d,known in zip(data,self.background(data)):
            jobs=[(step['turn'],step['service'],*c) for step,last in Reader.context(d)
                  for c in self.candidates(step,last,d,known[step['turn']])]
            p=self.model.predict_proba(self.hash.transform([x[-1] for x in jobs]))[:,1] if jobs else []
            best={}
            for (t,s,slot,value,_),v in zip(jobs,p):
                entry=(float(v),self.count[slot,value],value)
                if v>CUT and entry>best.get((t,s,slot),(0.,0,'')):
                    best[t,s,slot]=entry
            steps=[]
            for step in d['steps']:
                if step['kind']=='user':
                    found={slot:frozenset((e[2],)) for (t,s,slot),e in best.items()
                           if t==step['turn'] and s==step['service']}
                    step=dict(step,truth=step.get('truth',step['stated']),stated=found,
                              mentioned=step['mentioned']|found)
                steps.append(step)
            out.append(dict(d,steps=steps))
        return out

def quality(read,original):
    """Score newly settled values, leaving accepted same-slot proposals to admission."""
    c=Counter()
    for d,o in zip(read,original):
        new=changes(o)
        offered=defaultdict(set)
        for s,q in zip(d['steps'],o['steps']):
            if s['kind']=='system':
                for _,k,v in s['offers']:
                    offered[k]|=v
                continue
            want={k:v for k,v in new[s['turn'],s['service']].items() if k in q['stated'] or not offered[k]&v}
            c.update(right=sum(bool(s['gold'].get(k,frozenset())&v) for k,v in s['stated'].items()),
                     found=len(s['stated']),recalled=sum(bool(s['stated'].get(k,frozenset())&v) for k,v in want.items()),
                     wanted=len(want))
    return dict(c)|dict(precision=round(c['right']/c['found'],4),recall=round(c['recalled']/c['wanted'],4))

READERS=('base','memory','forms','both')

def score(readers,parts,held):
    """Admission learns from cross-fitted readings, then everything runs on held."""
    a,b,whole=readers
    noisy=b.read(parts[0])+a.read(parts[1])
    test=whole.read(held)
    X,y=training(noisy,'proposal')
    model=SlotAdmit('proposal').fit(X,y)
    table=evaluate(test,{},{k:ARMS[k] for k in ('latest_user','oracle')})
    cut=ASK['ask_proposal'][1]
    asked=np.array([ask_dialogue(d,model,lambda v:v>cut) for d in test])
    table['ask_proposal']=asked[:,:-1]
    return table,round(float(asked[:,-1].mean()),3),quality(test,held),whole.examples

def job(args):
    root,split,forms=args
    root=Path(root)
    acts=json.loads((root/'dialog_acts.json').read_text())
    train=dialogues(root/'train',acts)
    held=dialogues(root/split,acts,root/'v24'/'m24.zip',split)
    parts=(train[0::2],train[1::2],train)
    first=[MemoryReader(p,forms,False) for p in parts]
    second=[MemoryReader(p,forms,True,f) for p,f in zip(parts,first)]
    return score(first,parts,held),score(second,parts,held)

def run(root,split):
    """Each reader is scored on slots seen in annotations or gold plus any it
    invents, so read counts differ slightly between readers."""
    with Pool(2) as pool:
        found=dict(zip(READERS,[x for pair in pool.map(job,[(root,split,f) for f in (False,True)]) for x in pair]))
    root=Path(root)
    out={k:dict(n_fit=n,reading=q,questions_per_dialogue=a,arms=summary(t)) for k,(t,a,q,n) in found.items()}
    return dict(data=dict(train=digest(root/'train'),held=digest(root/split),
                          states=sha256((root/'v24'/'m24.zip').read_bytes()).hexdigest()),
                split=split,dialogues=len(found['base'][0]['oracle']),readers=out,
                contrasts={f'{a}-base:{arm}:{c}':compare_rates(found[a][0][arm],found['base'][0][arm],c)
                           for a in READERS[1:] for arm in ('latest_user','ask_proposal') for c in ('exact','false_memory')}|{
                f'both:ask_proposal-base:latest_user:{c}':compare_rates(found['both'][0]['ask_proposal'],
                    found['base'][0]['latest_user'],c) for c in ('exact','false_memory')})

def compare_rates(x,y,column):
    """Paired dialogue bootstrap of a rate difference with separate denominators."""
    rng=np.random.default_rng(19801)
    j=FIELDS.index(column)
    rate=lambda t,i:100*t[i,j].sum()/t[i,0].sum()
    whole=np.arange(len(x))
    draws=[]
    for _ in range(2000):
        i=rng.integers(0,len(x),len(x))
        draws.append(rate(x,i)-rate(y,i))
    return [round(float(v),3) for v in (rate(x,whole)-rate(y,whole),*np.quantile(draws,(.025,.975)))]

if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:3]),indent=1))

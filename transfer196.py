"""Test grounded admission and targeted questions on human-to-human MultiWOZ.

Dialogues and acts are MultiWOZ 2.2. Evaluation states are the corrected
MultiWOZ 2.4 annotations. Training states are the uncorrected 2.2 ones.
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

import numpy as np

from grounding195 import (Admit,ARMS,FIELDS,N_BOOT,SEED,compare,compile_dialogue,digest,evaluate,features,
                          keyword,load,norm,schema,summary,training)

PROPOSE=('Inform','Recommend','Select','OfferBook','OfferBooked','Book')

def convert(d,acts):
    """MultiWOZ dialogue in the 195 step format. Services are domains."""
    steps=[]
    state={}
    for t,turn in enumerate(d['turns']):
        act=acts[turn['turn_id']]['dialog_act']
        by={}
        kinds={}
        for name,pairs in act.items():
            domain,kind=name.split('-',1)
            domain=domain.lower()
            for slot,value in pairs:
                if slot!='none' and value not in ('?','none'):
                    by.setdefault((domain,kind),{})[slot]=frozenset((norm(value),))
            kinds.setdefault(domain,set()).add(kind)
        if turn['speaker']=='SYSTEM':
            for domain in d['services']:
                offers=[('OFFER',f'{domain}-{k}',v) for (dom,kind),vals in by.items()
                        if dom==domain and kind in PROPOSE for k,v in vals.items() if f'{domain}-{k}' in TRACKED]
                steps.append(dict(kind='system',turn=t,service=domain,offers=offers,
                    mentioned={s:v for _,s,v in offers},question='?' in turn['utterance'],
                    acts=['OFFER'] if offers else ['REQUEST'] if 'Request' in kinds.get(domain,()) else []))
        else:
            text=norm(turn['utterance'])
            for f in turn['frames']:
                domain=f['service']
                if domain not in d['services'] or 'state' not in f:
                    continue
                gold={k:frozenset(map(norm,v)) for k,v in f['state']['slot_values'].items()}
                stated={f'{domain}-{k}':v for (dom,kind),vals in by.items() if dom==domain and kind=='Inform'
                        for k,v in vals.items() if f'{domain}-{k}' in TRACKED}
                for k,v in gold.items():
                    if state.get((domain,k))!=v and any(x in text for x in v):
                        stated[k]=v
                    state[domain,k]=v
                steps.append(dict(kind='user',turn=t,service=domain,text=turn['utterance'],
                                  stated=stated,mentioned=stated,gold=gold))
    return dict(id=d['dialogue_id'],services=d['services'],steps=steps)

TRACKED=set('''attraction-area attraction-name attraction-type bus-day bus-departure bus-destination
bus-leaveat hospital-department hotel-area hotel-bookday hotel-bookpeople hotel-bookstay hotel-internet
hotel-name hotel-parking hotel-pricerange hotel-stars hotel-type restaurant-area restaurant-bookday
restaurant-bookpeople restaurant-booktime restaurant-food restaurant-name restaurant-pricerange
taxi-arriveby taxi-departure taxi-destination taxi-leaveat train-arriveby train-bookpeople train-day
train-departure train-destination train-leaveat'''.split())

WORDS=dict(zip('one two three four five six seven eight nine ten'.split(),map(str,range(1,11))))
SAME={'colleges':'college','museums':'museum','hotels':'hotel','guesthouses':'guesthouse','free':'yes','cheaply':'cheap'}

def canon(value):
    """Merge spelling variants between the two label versions, for every arm alike."""
    v=re.sub(r'^(the|a|an) ','',norm(value))
    v=v.replace('center','centre').replace('guest house','guesthouse').replace('moderately priced','moderate').replace("'",'')
    v=re.sub(r'\b(stars?|people|person|nights?|days?)\b','',v).strip() or v
    if len(v)<20:
        v=re.sub(r'^(centre|north|south|east|west)( of town| part| side| end| area)?.*$',r'\1',v)
    v=re.sub(r'^0(\d:\d\d)$',r'\1',v)
    v=SAME.get(v,v)
    return WORDS.get(v,v)

def canonical(d):
    clean=lambda m:{k:frozenset(map(canon,v)) for k,v in m.items()}
    for step in d['steps']:
        for key in ('mentioned','stated','gold'):
            if key in step:
                step[key]=clean(step[key])
        if 'offers' in step:
            step['offers']=[(a,k,frozenset(map(canon,v))) for a,k,v in step['offers']]
    return d

def corrected(archive,split):
    """Per-user-turn 2.4 states for one split."""
    with zipfile.ZipFile(archive) as z:
        ids=z.read(f'MULTIWOZ2.4/{dict(dev="val",test="test")[split]}ListFile.json').decode().split()
        logs=json.loads(z.read('MULTIWOZ2.4/data.json'))
    out={}
    for ident in ids:
        out[ident]=[]
        for turn in logs[ident]['log'][1::2]:
            state={}
            for domain,parts in turn['metadata'].items():
                for part in ('semi','book'):
                    for k,v in parts.get(part,{}).items():
                        if k!='booked' and isinstance(v,str) and v.strip().lower() not in ('','none','not mentioned'):
                            name=f"{domain}-{'book' if part=='book' else ''}{k.lower()}"
                            if name in TRACKED:
                                state[name]=[x.strip() for x in v.replace('>','|').split('|')]
            out[ident].append(state)
    return out

def relabel(d,states):
    i=0
    for turn in d['turns']:
        if turn['speaker']=='USER':
            state=states[min(i,len(states)-1)]
            i+=1
            for f in turn['frames']:
                f['state']={'slot_values':{k:v for k,v in state.items() if k.split('-')[0]==f['service']}}
    return d

class SlotAdmit(Admit):
    """Same learner, also crossing the reply with the last part of the slot name."""
    def rows(self,rows):
        for r in rows:
            out=features(*r,self.mode)
            if self.mode=='full':
                part=r[1]['slot'].split('-')[-1]
                out.update({f'{part}|{x}':1 for x in out if x.startswith('r=')})
            yield out
    def fit(self,rows,y):
        self.model.fit(self.hash.transform(self.rows(rows)),y)
        return self
    def __call__(self,rows):
        return self.model.predict_proba(self.hash.transform(self.rows(rows)))[:,1]

def logit(p):
    p=np.clip(p,1e-5,1-1e-5)
    return np.log(p/(1-p))

def venue(rows):
    """No learning: only a venue name proposed in the last turn deserves a question."""
    return [.5 if p['slot'].endswith('-name') and age==0 else 0. for _,p,age,_,_ in rows]

def ask_dialogue(d,score,ask):
    """Admit only what the user states or confirms. ask(p) spends one question on one
    slot value, never repeated, answered truthfully from the annotated state."""
    pending=defaultdict(dict)
    memory=defaultdict(dict)
    seen=defaultdict(set)
    asked=set()
    c=Counter()
    for step in d['steps']:
        s=step['service']
        seen[s]|=set(step['mentioned'])
        if step['kind']=='system':
            for act,slot,value in step['offers']:
                pending[s][slot]=dict(act=act,slot=slot,value=value,turn=step['turn'],
                    count=len(step['offers']),question=step['question'],acts=step['acts'])
            continue
        for slot in step['stated']:
            pending[s].pop(slot,None)
        waiting=[p for k,p in pending[s].items()
                 if not memory[s].get(k,frozenset())&p['value'] and (s,k,p['value']) not in asked]
        rows=[(step['text'],p,(step['turn']-1-p['turn'])//2,step['stated'],p['slot'] in memory[s]) for p in waiting]
        for p,v in zip(waiting,score(rows) if rows else []):
            if ask(v):
                asked.add((s,p['slot'],p['value']))
                if step['gold'].get(p['slot'],frozenset())&p['value']:
                    memory[s][p['slot']]=p['value']
                    del pending[s][p['slot']]
        memory[s].update(step['stated'])
        for slot in seen[s]|set(step['gold']):
            gold=step['gold'].get(slot)
            guess=memory[s].get(slot)
            hit=(gold is None and guess is None) or bool(gold and guess and gold&guess)
            c.update(n=1,exact=hit,false_memory=guess is not None and not hit,
                     missed=guess is None and gold is not None,known=gold is not None,answered=guess is not None)
    return [c[f] for f in FIELDS]+[len(asked)]

ASK={'ask_proposal':('proposal',.137),'ask_reply':('reply',.201),'ask_combined':('combined',.105),
     'ask_venue':('venue',.25),'scarce_proposal':('proposal',.363),'scarce_combined':('combined',.203),
     'ask_everything':('proposal',-1.)}

def ask_table(dialogues,models):
    out={k:np.array([ask_dialogue(d,models[m],lambda v,t=t:v>t) for d in dialogues]) for k,(m,t) in ASK.items()}
    # Random control: match the number of questions, never the outcome.
    budget=out['ask_proposal'][:,-1].sum()
    lo,hi=0.,1.
    for _ in range(12):
        rate=(lo+hi)/2
        rng=np.random.default_rng(SEED)
        out['ask_random']=np.array([ask_dialogue(d,models['venue'],lambda v:rng.random()<rate) for d in dialogues])
        lo,hi=(lo,rate) if out['ask_random'][:,-1].sum()>budget else (rate,hi)
    return out

def dialogues(folder,acts,archive=None,split=None):
    states=corrected(archive,split) if archive else None
    return [canonical(convert(relabel(d,states[d['dialogue_id']]) if states else d,acts[d['dialogue_id']]))
            for d in load(folder)]

def run(root,sgd_train,split):
    root=Path(root)
    acts=json.loads((root/'dialog_acts.json').read_text())
    archive=root/'v24'/'m24.zip'
    test=dialogues(root/split,acts,archive,split)
    source=[compile_dialogue(d,schema(sgd_train)) for d in load(sgd_train)]
    X,y=training(source,'full')
    zero={'keyword':keyword}|{m:Admit(m).fit(X,y) for m in ('proposal','reply','full')}
    X,y=training(dialogues(root/'train',acts),'full')
    human={'keyword':keyword,'venue':venue}|{m:SlotAdmit(m).fit(X,y) for m in ('proposal','reply','full')}
    human['combined']=lambda rows:1/(1+np.exp(-(logit(human['full'](rows))+logit(human['proposal'](rows)))/2))
    table=evaluate(test,human)
    table['transferred']=evaluate(test,zero,{'grounded':ARMS['grounded']})['grounded']
    asks=ask_table(test,human)
    table|={k:v[:,:-1] for k,v in asks.items()}
    out=summary(table)
    for k,v in asks.items():
        out[k]['questions_per_dialogue']=round(float(v[:,-1].mean()),3)
    floor,top=out['latest_user']['accuracy'],out['oracle']['accuracy']
    for v in out.values():
        v['gap_closed']=round((v['accuracy']-floor)/(top-floor),3)
    pairs=[('transferred','latest_user'),('grounded','latest_user'),('grounded','proposal_only'),
           ('ask_proposal','latest_user'),('ask_proposal','ask_random'),('ask_proposal','grounded'),
           ('ask_combined','ask_proposal'),('ask_proposal','ask_venue'),('scarce_combined','scarce_proposal')]
    return dict(data=dict(sgd_train=digest(sgd_train),train=digest(root/'train'),held=digest(root/split),
                          states=sha256(archive.read_bytes()).hexdigest()),
                split=split,dialogues=len(test),n_fit=len(y),arms=out,
                contrasts={f'{a}-{b}:{c}':compare(table,a,b,c) for a,b in pairs for c in ('exact','false_memory')})

if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:4]),indent=1))

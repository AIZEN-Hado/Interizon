"""Hold assistant proposals as pending until the user's reply grounds them.

Every arm sees the same structured assistant proposals and the same annotated
user-stated values. Only admission differs, and each arm runs on its own memory.
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import sys

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression

TOKEN=re.compile(r"[a-z]+'?[a-z]*|\d+|[?!]")
YES=set("yes yeah yep yup sure ok okay correct right perfect great good sounds works fine please confirm confirmed absolutely definitely exactly".split())
NO=set("no nope not don't doesn't isn't instead different another other else change actually rather wrong nah".split())
SEED=19501
N_BOOT=2000

def norm(text):
    return re.sub(r'\s+',' ',text.lower().replace('’',"'").strip())

def files(folder):
    return sorted(Path(folder).glob('dialogues_*.json'))

def digest(folder):
    h=sha256()
    for path in files(folder):
        h.update(path.read_bytes())
    return h.hexdigest()

def load(folder):
    return [d for path in files(folder) for d in json.loads(path.read_text())]

def schema(folder):
    return {s['service_name']:{x for i in s['intents'] for x in [*i['required_slots'],*i['optional_slots']]}
            for s in json.loads((Path(folder)/'schema.json').read_text())}

def compile_dialogue(d,slots):
    """Strip a dialogue to proposals, stated values, reply text and gold states."""
    steps=[]
    for t,turn in enumerate(d['turns']):
        for f in turn['frames']:
            s=f['service']
            values=[]
            for a in f['actions']:
                if a['slot'] in slots.get(s,()) and a['values']:
                    canon=a.get('canonical_values') or a['values']
                    values += [(a['act'],a['slot'],frozenset((norm(v),norm(c))))
                               for v,c in zip(a['values'],canon)]
            if turn['speaker']=='SYSTEM':
                offered=[v for v in values if v[0] in ('OFFER','CONFIRM')]
                steps.append(dict(kind='system',turn=t,service=s,offers=offered,
                    mentioned={v[1]:v[2] for v in values},question='?' in turn['utterance'],
                    acts=sorted({a['act'] for a in f['actions']})))
            else:
                steps.append(dict(kind='user',turn=t,service=s,text=turn['utterance'],
                    stated={k:v for act,k,v in values if act=='INFORM'},
                    mentioned={k:v for act,k,v in values},
                    gold={k:frozenset(map(norm,v)) for k,v in f['state']['slot_values'].items()}))
    return dict(id=d['dialogue_id'],services=d['services'],steps=steps)

def features(reply,p,age,stated,had,mode):
    out={}
    if mode!='reply':
        out.update({'act='+p['act']:1,f'age={min(age,4)}':1,f'had={had}':1,
                    'count=%d'%min(p['count'],5):1,f"question={p['question']}":1})
        for part in p['slot'].split('_'):
            out['slot='+part]=1
            out[f"act_slot={p['act']}_{part}"]=1
        for act in p['acts']:
            out['system='+act]=1
    if mode!='proposal':
        words=TOKEN.findall(norm(reply))
        for gram in set(words)|{a+'_'+b for a,b in zip(['<s>']+words,words+['</s>'])}:
            out['r='+gram]=1
            if mode=='full':
                out[f"{p['act']}|{'late' if age else 'now'}|{gram}"]=1
        out['length=%d'%min(len(words)//4,5)]=1
        out[f"same_slot={p['slot'] in stated}"]=1
        out[f"other_slot={bool(set(stated)-{p['slot']})}"]=1
        out['echo=%s'%any(v in norm(reply) for v in p['value'])]=1
    return out

class Admit:
    def __init__(self,mode):
        self.mode=mode
        self.hash=FeatureHasher(2**20,input_type='dict')
        self.model=LogisticRegression(C=1,solver='liblinear')
    def fit(self,rows,y):
        self.model.fit(self.hash.transform(features(*r,self.mode) for r in rows),y)
        return self
    def __call__(self,rows):
        return self.model.predict_proba(self.hash.transform(features(*r,self.mode) for r in rows))[:,1]

def keyword(rows):
    out=[]
    for reply,p,age,stated,had in rows:
        words=set(TOKEN.findall(norm(reply)))
        out.append(float(age==0 and bool(words&YES) and not words&NO))
    return out

def replay(dialogue,arm,score=None,persist=True,threshold=.5):
    """Yield (step, memory) after each user turn. Memory never sees gold, except in oracle."""
    pending=defaultdict(dict)
    memory=defaultdict(dict)
    log=[]
    for step in dialogue['steps']:
        s=step['service']
        if step['kind']=='system':
            if not persist:
                pending[s]={}
            for act,slot,value in step['offers']:
                pending[s][slot]=dict(act=act,slot=slot,value=value,turn=step['turn'],
                    count=len(step['offers']),question=step['question'],acts=step['acts'])
            if arm=='latest_any':
                for slot,value in step['mentioned'].items():
                    memory[s][slot]=value
            continue
        if arm not in ('latest_any','latest_user'):
            waiting=[p for k,p in pending[s].items()
                     if not (k in memory[s] and memory[s][k]&p['value'])]
            if arm=='oracle':
                verdict=[float(bool(step['gold'].get(p['slot'],frozenset())&p['value'])) for p in waiting]
            else:
                rows=[(step['text'],p,(step['turn']-1-p['turn'])//2,step['stated'],p['slot'] in memory[s])
                      for p in waiting]
                verdict=score(rows) if rows else []
            for p,v in zip(waiting,verdict):
                if v>threshold:
                    memory[s][p['slot']]=p['value']
                    del pending[s][p['slot']]
                    log.append((step['turn'],s,p['slot'],p['value'],p['turn']))
        for slot,value in (step['mentioned'] if arm=='latest_any' else step['stated']).items():
            memory[s][slot]=value
            pending[s].pop(slot,None)
            log.append((step['turn'],s,slot,value,step['turn']))
        yield step,dict(memory[s]),log

def training(dialogues,mode):
    """Teacher-forced examples: proposals not already in the annotated state."""
    X=[]
    y=[]
    for d in dialogues:
        pending=defaultdict(dict)
        state=defaultdict(dict)
        for step in d['steps']:
            s=step['service']
            if step['kind']=='system':
                for act,slot,value in step['offers']:
                    pending[s][slot]=dict(act=act,slot=slot,value=value,turn=step['turn'],
                        count=len(step['offers']),question=step['question'],acts=step['acts'])
                continue
            for slot,p in list(pending[s].items()):
                good=bool(step['gold'].get(slot,frozenset())&p['value'])
                if not state[s].get(slot,frozenset())&p['value']:
                    X.append((step['text'],p,(step['turn']-1-p['turn'])//2,step['stated'],slot in state[s]))
                    y.append(good)
                if good or slot in step['stated']:
                    del pending[s][slot]
            state[s]=step['gold']
    return X,np.array(y)

FIELDS=('n','exact','false_memory','missed','known','answered')

def score_dialogue(d,arm,**kw):
    c=Counter()
    seen=defaultdict(set)
    it=iter(d['steps'])
    for step,memory,_ in replay(d,arm,**kw):
        for other in it:
            seen[other['service']]|=set(other['mentioned'])
            if other is step:
                break
        for slot in seen[step['service']]|set(step['gold']):
            gold=step['gold'].get(slot)
            guess=memory.get(slot)
            hit=(gold is None and guess is None) or bool(gold and guess and gold&guess)
            c.update(n=1,exact=hit,false_memory=guess is not None and not hit,
                     missed=guess is None and gold is not None,known=gold is not None,
                     answered=guess is not None)
    return [c[f] for f in FIELDS]

ARMS={'latest_any':{},'latest_user':{},'keyword':dict(score='keyword'),
      'proposal_only':dict(score='proposal'),'reply_only':dict(score='reply'),
      'grounded_expiring':dict(score='full',persist=False),'grounded':dict(score='full'),'oracle':{}}

def evaluate(dialogues,models,arms=ARMS):
    return {name:np.array([score_dialogue(d,name,**{k:models[v] if k=='score' else v for k,v in kw.items()})
                           for d in dialogues]) for name,kw in arms.items()}

def summary(table):
    out={}
    for name,a in table.items():
        t=dict(zip(FIELDS,map(int,a.sum(0))))
        out[name]=t|{'accuracy':round(t['exact']/t['n'],4),'false_rate':round(t['false_memory']/t['n'],4),
                     'missed_rate':round(t['missed']/t['n'],4)}
    return out

def compare(table,a,b,column):
    rng=np.random.default_rng(SEED)
    x,y,n=table[a][:,FIELDS.index(column)],table[b][:,FIELDS.index(column)],table[a][:,0]
    draws=[]
    for _ in range(N_BOOT):
        i=rng.integers(0,len(n),len(n))
        draws.append(100*(x[i].sum()-y[i].sum())/n[i].sum())
    return [round(float(v),3) for v in (100*(x.sum()-y.sum())/n.sum(),*np.quantile(draws,(.025,.975)))]

def durable(dialogues,model):
    """Journal proposals and grounding, reopen, and check every historical read."""
    import tempfile
    checks=wrong=0
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'journal'
        db=sqlite3.connect(path)
        db.execute('CREATE TABLE grounded(id INTEGER PRIMARY KEY,dialogue,service,slot,known INTEGER,proposed INTEGER,value)')
        db.execute('CREATE INDEX lookup ON grounded(dialogue,service,slot,known,id)')
        expected=[]
        for d in dialogues:
            log=[]
            for step,memory,log in replay(d,'grounded',score=model):
                expected.append((d['id'],step['service'],step['turn'],memory))
            db.executemany('INSERT INTO grounded(dialogue,service,slot,known,proposed,value) VALUES(?,?,?,?,?,?)',
                           [(d['id'],s,k,t,p,json.dumps(sorted(v))) for t,s,k,v,p in log])
        db.commit()
        db.close()
        db=sqlite3.connect(path)
        for ident,service,turn,memory in expected:
            rows=db.execute('''SELECT slot,value FROM grounded WHERE dialogue=? AND service=? AND known<=?
                               ORDER BY known,id''',(ident,service,turn))
            checks+=1
            wrong+={k:frozenset(json.loads(v)) for k,v in rows}!=memory
        db.close()
    return dict(reads=checks,mismatched=wrong)

def run(train,held):
    fit=[compile_dialogue(d,schema(train)) for d in load(train)]
    test=[compile_dialogue(d,schema(held)) for d in load(held)]
    models={'keyword':keyword}
    X,y=training(fit,'full')
    for mode in ('proposal','reply','full'):
        models[mode]=Admit(mode).fit(X,y)
    table=evaluate(test,models)
    known=set(schema(train))
    new=np.array([not set(d['services'])&known for d in test])
    strongest=max((k for k in table if k not in ('grounded','grounded_expiring','oracle')),
                  key=lambda k:table[k][:,1].sum())
    return dict(data=dict(train=digest(train),held=digest(held)),n_fit=len(y),dialogues=len(test),
        unseen_only=int(new.sum()),all=summary(table),
        unseen=summary({k:v[new] for k,v in table.items()}),strongest_control=strongest,
        contrasts={f'grounded-{b}:{c}':compare(table,'grounded',b,c)
                   for b in ('latest_any','latest_user','proposal_only','reply_only','keyword','grounded_expiring','oracle')
                   for c in ('exact','false_memory','missed')},
        durable=durable(test,models['full']))

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2]),indent=1))

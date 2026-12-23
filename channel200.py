"""Re-score targeted questions when people answer the way callers do in 199.

confirm  "Shall I note the Acorn?"   a wrong value is rejected with chance `catch`
open     "Which hotel did you want?" the caller voices the settled value with
         chance `repeat`; a wrong answer echoes the agent's proposal with chance
         `echo` and is some other value otherwise
agree    open, but remember the answer only if it equals the proposal the agent
         was already holding. A "yes" repeats what was just heard, so it is not a
         second origin; an unprompted matching answer is.
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from multiprocessing import Pool
from pathlib import Path
import pickle
import sys

import numpy as np

from endtoend197 import dialogues
from grounding195 import FIELDS,training
from memory198 import MemoryReader
from transfer196 import ASK,SlotAdmit

CATCH=1/3
REPEAT=39/46
DRAWS=20
OTHER=frozenset(('another value',))

def fit(args):
    root,i=args
    train=dialogues(root/'train',json.loads((root/'dialog_acts.json').read_text()))
    part=(train[0::2],train[1::2],train)[i]
    return MemoryReader(part,True,True,MemoryReader(part,True,False))

def build(root,out):
    """Cache the 198 reader's dev and test readings with its proposal model."""
    root=Path(root)
    acts=json.loads((root/'dialog_acts.json').read_text())
    with Pool(2) as pool:
        a,b,whole=pool.map(fit,[(root,i) for i in range(3)],chunksize=1)
    train=dialogues(root/'train',acts)
    X,y=training(b.read(train[0::2])+a.read(train[1::2]),'proposal')
    model=SlotAdmit('proposal').fit(X,y)
    for split in ('dev','test'):
        held=whole.read(dialogues(root/split,acts,root/'v24'/'m24.zip',split))
        Path(f'{out}-{split}.pkl').write_bytes(pickle.dumps((model,held)))

def chance(*key):
    return int(sha256('|'.join(map(str,key)).encode()).hexdigest()[:12],16)/16**12

def second_look(first,truth,proposal,right,repeat,echo,same,*key):
    """Ask once more; keep a value only if two of proposal and both answers agree."""
    if chance(*key,'same')<same:
        again=first
    elif chance(*key,'again')<repeat:
        again=truth or None
    else:
        again=proposal if not right and chance(*key,'echo again')<echo else frozenset(('a third value',))
    if again and again&proposal:
        return proposal
    return first if again and again&first else None

def play(d,score,policy,catch,repeat,echo,draw,cut,same=0):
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
            if policy=='never' or v<=cut:
                continue
            slot=p['slot']
            asked.add((s,slot,p['value']))
            u=chance(draw,d['id'],s,slot,step['turn'])
            truth=step['gold'].get(slot)
            right=bool(truth and truth&p['value'])
            # With no settled value an honest open answer is "none yet".
            c['confirm' if policy=='confirm' else 'open']+=1
            if policy=='confirm':
                answer=p['value'] if right or u>=catch else None
            else:
                parrot=not right and chance(draw,d['id'],s,slot,step['turn'],'echo')<echo
                answer=(truth or None) if u<repeat else p['value'] if parrot else OTHER
                if policy in ('agree','recheck','strict') and answer and not answer&p['value']:
                    first,answer=answer,None
                    if policy!='agree':
                        c['open']+=1
                        answer=second_look(first,truth,p['value'],right,repeat,echo,same,
                                           draw,d['id'],s,slot,step['turn'])
                        if policy=='strict' and answer and not answer&p['value']:
                            answer=None
            if answer:
                memory[s][slot]=answer
                pending[s].pop(slot,None)
        memory[s].update(step['stated'])
        for slot in seen[s]|set(step['gold']):
            gold=step['gold'].get(slot)
            guess=memory[s].get(slot)
            hit=(gold is None and guess is None) or bool(gold and guess and gold&guess)
            c.update(n=1,exact=hit,false_memory=guess is not None and not hit,
                     missed=guess is None and gold is not None,known=gold is not None,answered=guess is not None)
    return [c[f] for f in FIELDS]+[c['confirm'],c['open']]

def table(data,score,policy,catch,repeat,echo,cut=ASK['ask_proposal'][1],same=0):
    draws=1 if policy=='never' or policy=='confirm' and catch in (0,1) else DRAWS
    return np.mean([[play(d,score,policy,catch,repeat,echo,i,cut,same) for d in data] for i in range(draws)],0)

def rates(t):
    a=t.sum(0)
    return dict(accuracy=round(a[1]/a[0],4),false_rate=round(a[2]/a[0],4),missed_rate=round(a[3]/a[0],4),
                confirm_questions=round(a[-2]/len(t),3),open_questions=round(a[-1]/len(t),3))

def contrast(x,y,j):
    rng=np.random.default_rng(20001)
    f=lambda i:100*(x[i,j].sum()/x[i,0].sum()-y[i,j].sum()/y[i,0].sum())
    boot=[f(rng.integers(0,len(x),len(x))) for _ in range(2000)]
    return [round(float(v),3) for v in (f(np.arange(len(x))),*np.quantile(boot,(.025,.975)))]

LOW,HIGH=.7178,.5625   # 199 Wilson limits least kind to open and kindest to confirm
ARMS={'never':('never',1,1,0),'truthful confirm (as in 196-198)':('confirm',1,1,0),
      'confirm':('confirm',CATCH,REPEAT,0),'open':('open',CATCH,REPEAT,.5),'agree':('agree',CATCH,REPEAT,.5),
      'always yes':('confirm',0,REPEAT,0),'worst confirm':('confirm',HIGH,LOW,1),
      'worst open':('open',HIGH,LOW,1),'worst agree':('agree',HIGH,LOW,1)}

def run(path):
    model,data=pickle.load(open(path,'rb'))
    tables={k:table(data,model,*v) for k,v in ARMS.items()}
    pairs=[('confirm','never'),('open','never'),('agree','never'),('open','confirm'),('agree','confirm'),('agree','open'),
           ('worst agree','never'),('worst agree','worst confirm'),('worst agree','worst open')]
    return dict(dialogues=len(data),arms={k:rates(v) for k,v in tables.items()},
                contrasts={f'{a} - {b}: {c}':contrast(tables[a],tables[b],FIELDS.index(c))
                           for a,b in pairs for c in ('exact','false_memory')})

if __name__=='__main__':
    if sys.argv[1]=='build':
        build(*sys.argv[2:4])
    else:
        print(json.dumps(run(sys.argv[1]),indent=1))

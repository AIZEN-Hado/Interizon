"""Natural sentence premises on an explicitly synthetic two-clock replay."""
from collections import Counter,defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

from dialogue180 import LABEL,training
from finqa158 import Doc,lexical
from long120 import Dense
from roles182 import features
from stance175 import Model

SEED=18331
N=64
CAP=4
KINDS=('replace','conflict','late_known','future_effect','different_actor','unknown')
P='Entailment'
C='Contradiction'
U='NotMentioned'

@dataclass(frozen=True)
class Event:
    pair:dict
    effective:int
    private_order:int
    speaker:str

def sample(test,seed=SEED,excluded=()):
    root=Path(__file__).resolve().parent
    used={r['id'] for n in ('dialogue180','roles181','roles182')
          for r in json.loads((root/f'{n}.json').read_text())['rows']}
    groups=defaultdict(lambda:defaultdict(list))
    for row in test:
        if row['id'] not in used and len(row['sentence1'].split())<=80:
            groups[row['sentence2']][row['label']].append(row)
    eligible=[(q,g) for q,g in groups.items() if all(g[k] for k in LABEL)
              and sha256(q.encode()).hexdigest()[:20] not in excluded]
    return sorted(eligible,key=lambda x:sha256(f'{seed}:{x[0]}'.encode()).digest())[:N]

def scenarios(q,g,rng):
    positive=rng.choice(g['positive'])
    negative=rng.choice(g['negative'])
    noise=list(g['neutral'])
    kind_rows={
        'replace':((2,6,'self',2),(5,6,'self',3),C),
        'conflict':((5,6,'self',2),(5,6,'self',3),'Conflict'),
        'late_known':((3,6,'self',2),(5,6,'self',20),P),
        'future_effect':((4,6,'self',3),(9,6,'self',2),P),
        'different_actor':((4,6,'self',2),(5,6,'peer',3),P),
        'unknown':((4,6,'peer',2),(8,6,'self',3),U),
    }
    for kind in KINDS:
        a,b,gold=kind_rows[kind]
        # Fill the four-source competition with eligible unasserted dialogue.
        remarks=[Event(noise[j%len(noise)],rng.randrange(1,7),j+4,'self') for j in range(7)]
        events=[Event(positive,a[0],a[3],a[2]),Event(negative,b[0],b[3],b[2]),*remarks]
        rng.shuffle(events)
        yield kind,events,6,11,gold

def decide(rows,stance):
    found=[(event.effective,stance(event),event.pair['id']) for event in rows]
    found=[row for row in found if row[1]!=U]
    if not found:
        return U,()
    tick=max(row[0] for row in found)
    last=[row for row in found if row[0]==tick]
    labels={row[1] for row in last}
    return (next(iter(labels)) if len(labels)==1 else 'Conflict'),tuple(sorted({p[2] for p in last}))

def rankings(q,active,similarity):
    docs=[Doc(e.pair['id'],e.pair['sentence1']) for e in active]
    lex=lexical(q,docs)
    mx=max(lex,default=0.)
    lex=[value/max(mx,1e-9) for value in lex]
    lookup=lambda name,i:{
        'recency':(active[i].effective,),
        'temporal_bm25':(lex[i]+.12*active[i].effective/6,),
        'dense':(similarity[active[i].pair['id']],),
    }[name]+(active[i].effective,-active[i].private_order)
    return {m:[active[i] for i in sorted(range(len(active)),key=lambda i:lookup(m,i),reverse=True)[:CAP]]
            for m in ('recency','temporal_bm25','dense')}

def run(dev,test,dense_dir):
    groups=sample(test)
    assert len(groups)==N
    chosen=[row for _,g in groups for rows in g.values() for row in rows]
    model_rows=training(dev,chosen)
    outcomes=[LABEL[x['label']] for x in model_rows]
    model=Model([features(x,'numeric') for x in model_rows],outcomes)
    dense=Dense(dense_dir)
    rng=random.Random(SEED)
    out=[]
    for q,group in groups:
        relatives=sum(group.values(),[])
        ids={r['id']:r for r in relatives}
        vectors=dense.embed([q]+[r['sentence1'] for r in ids.values()])
        similar=dict(zip(ids,vectors[1:]@vectors[0],strict=True))
        predictions={r['id']:max(values,key=values.__getitem__) for r,values in zip(
            ids.values(),model.probabilities([features(r,'numeric') for r in ids.values()]),strict=True)}
        label=lambda e:LABEL[e.pair['label']]
        for kind,events,t,k,gold in scenarios(q,group,rng):
            active=[e for e in events if e.effective<=t and e.private_order<=k and e.speaker=='self']
            actual,proof=decide(active,label)
            assert actual==gold
            arms=rankings(q,active,similar)
            arms['all_visible']=active
            metrics={}
            for name,selected in arms.items():
                if name!='all_visible':
                    assert len(selected)<=CAP and all(r in active for r in selected)
                source,_=decide(selected,label)
                pred,why=decide(selected,lambda e:predictions[e.pair['id']])
                metrics[name]=dict(oracle_correct=source==gold,exact=pred==gold,decision=pred,
                    evidence=set(proof)<=set(e.pair['id'] for e in selected),
                    exact_receipt=tuple(proof)==tuple(why),
                    unsupported=gold==U and pred!=U,
                    missed_conflict=gold=='Conflict' and pred!='Conflict',
                    false_support=gold in (C,'Conflict') and pred==P)
            out.append(dict(anchor=sha256(q.encode()).hexdigest()[:20],kind=kind,gold=gold,metrics=metrics))
    return out

if __name__=='__main__':
    print(json.dumps(run(*(json.loads(Path(p).read_text()) for p in sys.argv[1:3]),sys.argv[3]),indent=2))

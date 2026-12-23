"""Explicit utterance-slot features and a held-out triple diagnostic."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from dialogue180 import LABEL,metrics,training
from long120 import terms
from stance175 import Model,features

SEED=18137
N=400
RULES=(
 ('live_in_citystatecountry',r'(?P<s>i|we|he|she|they) (?:currently )?(?:live|lives|reside|resides|am living) in (?P<v>[^.!?;,]+)'),
 ('employed_by_general',r'(?P<s>i|we|he|she|they) (?:currently )?work(?:s)? (?:at|for) (?P<v>[^.!?;,]+)'),
 ('has_profession',r'(?P<s>i|he|she|they|we) (?:am|is|are) (?:(?:currently|also) )?(?:a|an) (?P<v>[^.!?;,]+)'),
 ('has_age',r'(?P<s>i|he|she|they|we) (?:am|is|are) (?P<v>\d{1,3}) years? old'),
 ('have_pet',r'(?P<s>i|we|he|she|they) (?:have|has) (?P<v>[^.!?;,]*\b(?:dog|cat|dogs|cats|hamster|parrot)\b[^.!?;,]*)'),
 ('preference',r'(?P<s>i|we|he|she|they) (?P<n>do not |does not |never )?(?:like|likes|love|loves|enjoy|enjoys|hate|hates|dislike|dislikes) (?P<v>[^.!?;,]+)'),
)
PART=re.compile(r'[.!?;,]+|\b(?:but|although|however)\b',re.I)
NEGATION=re.compile(r'\b(?:not|never|hate|hates|dislike|dislikes)\b',re.I)
NUM_WORDS=dict(zip('one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(),map(str,range(1,21))))
COMMON={'a','an','the','very','really','quite','right','now','currently','just'}
ROLE={'i','we','he','she','they','you','my','your','our','his','her','their'}

@dataclass(frozen=True)
class Slot:
    subject:str
    relation:str
    terms:tuple[str,...]
    negative:bool=False

def slots(text):
    selected=[]
    for clause in PART.split(text.casefold()):
        clause=' '.join(clause.split())
        for rel,pattern in RULES:
            if m:=re.fullmatch(pattern,clause):
                value=tuple(NUM_WORDS.get(x,x) for x in terms(m['v']) if x not in COMMON)
                if value:
                    selected.append(Slot(m['s'],rel,value,bool(NEGATION.search(clause))))
                break
    return selected

def triple(x):
    if len(x)!=3 or any(not str(v) or v=='<none>' for v in x):
        return []
    return [Slot(x[0],x[1],tuple(terms(x[2])))]

def relation_features(a,b,scope):
    tagged={scope+':both':int(bool(a and b))}
    for left in a:
        for right in b:
            common=set(left.terms)&set(right.terms)
            same_rel=left.relation==right.relation
            same_who=left.subject==right.subject
            tags={f'predicate={left.relation}' if same_rel else 'different_predicate',
                  'same_actor' if same_who else 'different_actor'}
            if same_who and same_rel:
                tags.add('same_slot')
                tags.add('same_value' if left.terms==right.terms else 'different_value')
                tags.add('contrary_sign' if left.negative!=right.negative else 'same_sign')
                tags.add('overlap_value' if common else 'disjoint_value')
                if not common:
                    tags.add(f'disjoint={left.relation}')
            for t in tags:
                tagged[scope+':'+t]=1
    return tagged

def pairfeatures(row,mode):
    text1,text2=row['sentence1'],row['sentence2']
    base=features(text2,text1)
    if mode!='lexical':
        base.update(relation_features(slots(text1),slots(text2),'surface'))
        w1,w2=(set(terms(t)) for t in (text1,text2))
        n1={NUM_WORDS.get(t,t) for t in w1 if t.isdigit() or t in NUM_WORDS}
        n2={NUM_WORDS.get(t,t) for t in w2 if t.isdigit() or t in NUM_WORDS}
        base.update(two_numbers=bool(n1 and n2),changing_number=bool(n1 and n2 and n1.isdisjoint(n2)),
                    changing_negation=bool(NEGATION.search(text1))!=bool(NEGATION.search(text2)),
                    pronoun_asymmetry=bool((w1&ROLE)!=(w2&ROLE)),
                    lexical_containment=len(w1&w2)/max(1,min(len(w1),len(w2))))
    if mode=='metadata':
        base.update(relation_features(triple(row['triple1']),triple(row['triple2']),'annotated'))
    return base

def sample(test):
    prior={r['id'] for r in json.loads(Path(__file__).with_name('dialogue180.json').read_text())['rows']}
    selected=[]
    counts=Counter()
    for row in sorted(test,key=lambda x:sha256(f'{SEED}:{x["id"]}'.encode()).digest()):
        if row['id'] not in prior and counts[row['label']]<N:
            counts[row['label']]+=1
            selected.append(row)
    assert counts==dict.fromkeys(LABEL,N)
    return selected

def run(dev,test):
    quota=sample(test)
    rows=training(dev,quota)
    labels=[LABEL[x['label']] for x in rows]
    predictions={}
    for mode in ('lexical','slots','metadata'):
        m=Model([pairfeatures(r,mode) for r in rows],labels)
        estimates=m.probabilities([pairfeatures(r,mode) for r in quota])
        predictions[mode]=[max(sorted(r),key=r.__getitem__) for r in estimates]
    out=[]
    for i,row in enumerate(quota):
        diagnostics=[x[1] for x in (row['triple1'],row['triple2']) if len(x)==3]
        gold=LABEL[row['label']]
        out.append(dict(id=row['id'],label=gold,kind=row['dtype'],relation=diagnostics,
                        surface_both=bool(slots(row['sentence1']) and slots(row['sentence2'])),
                        predictions={k:v[i] for k,v in predictions.items()},
                        scores={k:metrics(v[i],gold) for k,v in predictions.items()}))
    return dict(n_train=len(rows),rows=out)

if __name__=='__main__':
    inputs=[json.loads(Path(p).read_text()) for p in sys.argv[1:3]]
    print(json.dumps(run(*inputs),indent=2))

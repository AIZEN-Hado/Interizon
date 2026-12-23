"""Test net-expense attribution with independent price and reimbursement slots."""
from collections import Counter
from dataclasses import dataclass
import json
import random
import re

from proof_memory import ProofMemory
from scope148 import Note, result

SEEDS=(15409,15427,15439,15463)
ITEMS=('phone case','wool scarf','desk lamp','bike lock','lunch bag','garden fork')
FLAG=re.compile(r'\b(?:card|cash|money|reimbursed|refunded)\b',re.I)
PURCHASE=re.compile(r'I bought the (?P<item>[a-z ]+?) for \$(?P<cash>\d+)(?: using (?P<fund>my|her|his) (?P<source>card|cash|money))?\.',re.I)
REBATE=re.compile(r'They reimbursed (?P<who>me|her|him) \$(?P<cash>\d+) for the (?P<item>[a-z ]+)\.',re.I)

@dataclass(frozen=True)
class Entry:
    item:str
    role:str
    cents:int
    tender:str

def extract(text,labels):
    if m:=PURCHASE.fullmatch(text):
        payer='self' if m['fund'] in (None,'my') else 'other'
        e=Entry(m['item'],'price',int(m['cash'])*100 if payer=='self' else 0,payer)
    elif m:=REBATE.fullmatch(text):
        if m['who']!='me':
            return None
        e=Entry(m['item'],'rebate',int(m['cash'])*100,'self')
    else:
        return None
    return e if e.item in labels else None

def typed(labels,notes,cutoff,known):
    db=ProofMemory(':memory:')
    # A declared list closes purchase item membership. The simulator
    # additionally declares the transaction log complete as of cutoff.
    parts=[f'{label}:price' for label in labels]
    db.append([('owner','price','',0,parts),
               ('owner','rebate','',0,[f'{item}:rebate' for item in labels])])
    db.append([('owner','rebate',f'{item}:rebate',0,0) for item in labels])
    try:
        for note in notes[:known]:
            if note.owner!='owner':
                continue
            e=extract(note.text,labels)
            if e:
                db.append([('owner',e.role,f'{e.item}:{e.role}',note.tick,e.cents)])
        price=db.total('owner','price',effective=cutoff)
        rebate=db.total('owner','rebate',effective=cutoff)
        return (price.value-rebate.value if price.value is not None and rebate.value is not None
                and price.value>=rebate.value else None)
    finally:
        db.close()

def trial(seed):
    rng=random.Random(seed)
    for i in range(144):
        case=('plain','own','other','rebate','other_rebate','corrected',
              'conflict','future','missing','old_rebate','ambiguous','false_role')[i%12]
        a,b=rng.sample(ITEMS,2)
        x,y=rng.randrange(25,75),rng.randrange(85,150)
        rows=[Note('owner',1,f'I bought the {a} for ${x}.'),
              Note('owner',2,f'I bought the {b} for ${y}.')]
        expected=(x+y)*100
        if case in ('own','other','conflict','corrected'):
            rows[1]=Note('owner',2,f'I bought the {b} for ${y} using '+('my' if case=='own' else 'her')+' card.')
            if case!='own':
                expected=x*100
        if case=='corrected':
            rows.append(Note('owner',4,f'I bought the {b} for ${y} using my cash.'))
            expected=(x+y)*100
        if case=='conflict':
            rows.append(Note('owner',2,f'I bought the {b} for ${y} using my card.'))
            expected=None
        if case in ('rebate','other_rebate','future','old_rebate'):
            recipient='her' if case=='other_rebate' else 'me'
            tick=9 if case=='future' else 3
            rows.append(Note('owner',tick,f'They reimbursed {recipient} $15 for the {b}.'))
            if case in ('rebate','old_rebate'):
                expected-=1500
            if case=='old_rebate':
                rows.append(Note('owner',2,f'They reimbursed me $5 for the {b}.'))
        if case=='missing':
            rows.pop()
            expected=None
        if case=='ambiguous':
            rows[1]=Note('owner',2,f'I bought the {b} for ${y} using a borrowed card.')
            expected=None
        if case=='false_role':
            rows[1]=Note('friend',2,rows[1].text)
            expected=None
        rng.shuffle(rows)
        yield case,[a,b],rows,6,len(rows),expected
        # A second as-known prefix checks a late-ingested valid correction.
        if case=='corrected':
            before=[r for r in rows if r.tick<4]
            yield 'knowledge_prefix',[a,b],before+[
                r for r in rows if r.tick==4],6,len(before),x*100

def run():
    stats={}
    for seed in SEEDS:
        for kind,labels,rows,tick,known,gold in trial(seed):
            visible=rows[:known]
            values={
                'grammar':result(labels,visible,tick,'actor'),
                'abstain_clause':result(labels,[n for n in visible if not FLAG.search(n.text)],tick,'actor'),
                'typed':typed(labels,rows,tick,known),
            }
            for method,value in values.items():
                row=stats.setdefault(method,{}).setdefault(kind,Counter())
                row.update(n=1,exact=value==gold,covered=gold is not None and value==gold,
                           unsupported=gold is None and value is not None,
                           wrong=gold is not None and value is not None and gold!=value)
    return stats

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

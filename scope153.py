"""Role-anchored payments under alternative report and possessive syntax."""
from collections import Counter
import json
import random

from scope148 import Note, result

SEEDS=(15313,15331,15349,15359)
LABELS=('watch strap','picture book','hand towel','file box','name badge','camera lens')
FRAMES=(
 ('first_person','I purchased the {b} for ${y}.',True,False),
 ('named_cost','The {b} cost me ${y}.',True,False),
 ('single_antecedent','The {b} arrived. That cost me ${y}.',True,False),
 ('idiom','I shelled out ${y} for the {b}.',True,False),
 ('embedded_genuine','I remember I paid ${y} for the {b}.',True,False),
 ('temporal_correction','Actually, I paid ${y} for the {b}.',True,True),
 ('friend','My coworker paid ${y} for the {b}.',False,False),
 ('second','You spent ${y} on the {b}.',False,False),
 ('reported','I told my sister she paid ${y} for the {b}.',False,False),
 ('recipient','The {b} cost my sister ${y}.',False,False),
 ('because','I paid ${y} in taxes because my brother bought the {b}.',False,False),
 ('quoted','She said “I paid ${y} for the {b}.”',False,False),
 ('possessive','I bought my sister a {b} using her debit card for ${y}.',False,False),
)

def run():
    trials={}
    for seed in SEEDS:
        rng=random.Random(seed)
        for kind,pattern,positive,correction in FRAMES:
            for _ in range(10):
                a,b=rng.sample(LABELS,2)
                x,y=rng.randrange(20,80),rng.randrange(100,200)
                notes=[Note('owner',1,f'I paid ${x} for my {a}.'),
                       Note('owner',3,pattern.format(b=b,y=y))]
                if correction:
                    notes += [Note('owner',2,f'I paid ${y-20} for the {b}.'),
                              Note('owner',7,f'I paid ${y-10} for the {b}.')]
                rng.shuffle(notes)
                for method in ('quote_scoped','actor_no_carry','actor'):
                    observed=result([a,b],notes,4,method)
                    gold=(x+y)*100 if positive else None
                    entry=trials.setdefault(method,{}).setdefault(kind,Counter())
                    entry.update(n=1,exact=gold==observed,
                                 supported=positive and gold==observed,
                                 unsupported=not positive and observed is not None)
    return trials

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

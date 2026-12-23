"""Adversarial antecedents with fixed positive coverage checks."""
from collections import Counter
import json
import random

from scope148 import Note, result

SEEDS=(14909,14927,14947,14973)
LABELS=('map folder','canvas bag','wool coat','hand saw','rail kit',
        'salad bowl','cooler bag','bike light','door mat','paint brush')
FRAMES=(
    ('clear_arrival','The {item} arrived. It cost me ${amount}.',True),
    ('clear_pickup','I picked up the {item}. That cost ${amount}.',True),
    ('clear_received','I received the {item}. It cost ${amount}.',True),
    ('clear_unseen','I finally found the {item} at the market. It cost me ${amount}.',True),
    ('other_object','I returned the {item} and picked up my old kettle. It cost ${amount}.',False),
    ('outside_scope','The {item} was beside the waffle iron I purchased. It cost ${amount}.',False),
    ('reported','My roommate said she received the {item}. It cost her ${amount}.',False),
    ('possible','I might pick up the {item}. It cost ${amount}.',False),
    ('quoted','My neighbor wrote "The {item} arrived." It cost her ${amount}.',False),
    ('negated','I did not receive the {item}. It cost ${amount}.',False),
    ('deceptive_role','I received the {item} for my sister. It cost her ${amount}.',False),
)

def run():
    summary={}
    for seed in SEEDS:
        rng=random.Random(seed)
        for kind,frame,supported in FRAMES:
            for _ in range(8):
                a,b=rng.sample(LABELS,2)
                x,y=rng.randint(12,77),rng.randint(79,181)
                notes=[Note('owner',1,f'I paid ${x} for the {a}.'),
                       Note('owner',2,frame.format(item=b,amount=y)),
                       Note('owner',3,'I paid $190 for an umbrella.')]
                rng.shuffle(notes)
                gold=(x+y)*100 if supported else None
                for method in ('sentence','bind','guarded'):
                    got=result([a,b],notes,7,method)
                    counts=summary.setdefault(method,{}).setdefault(kind,Counter())
                    counts.update(n=1,correct=got==gold,
                                  resolved=gold is not None and got==gold,
                                  unsupported=gold is None and got is not None)
    return summary

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

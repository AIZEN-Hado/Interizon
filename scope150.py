"""Quotation fixes, including a note-level abstention control."""
from collections import Counter
import json
import random

from scope148 import Note,result

SEEDS=(15013,15029,15047,15061)
FRAMES=(
 ('quoted_link','My father wrote "The {item} arrived." It cost him ${price}.',False),
 ('curly_link','Her message read “I bought the {item}.” It cost her ${price}.',False),
 ('quoted_total','The seller said "I paid ${price} for the {item}." I declined.',False),
 ('reported_unquoted','My cousin paid ${price} for the {item}.',False),
 ('bad_quote','I heard "I paid ${price} for the {item}.',False),
 ('second_person','You paid ${price} for the {item}.',False),
 ('separate_quote','They said "Hello." I paid ${price} for the {item}.',True),
 ('separate_curly','He replied “Sounds good!” I paid ${price} for the {item}.',True),
 ('direct_before','I paid ${price} for the {item}. The vendor said "Thanks."',True),
 ('ordinary','I paid ${price} for the {item}.',True),
)
LABELS=('photo album','key ring','recipe binder','coat rack','lint brush','yoga mat')

def run():
    scored={}
    for seed in SEEDS:
        rng=random.Random(seed)
        for name,frame,valid in FRAMES:
            for _ in range(10):
                a,b=rng.sample(LABELS,2)
                x,y=rng.randint(10,55),rng.randint(61,175)
                rows=[Note('owner',2,f'I paid ${x} for the {a}.'),
                      Note('owner',3,frame.format(item=b,price=y))]
                rng.shuffle(rows)
                gold=(x+y)*100 if valid else None
                for method in ('guarded','quote_abstain','quote_scoped'):
                    found=result([a,b],rows,4,method)
                    stats=scored.setdefault(method,{}).setdefault(name,Counter())
                    stats.update(n=1,correct=found==gold,covered=valid and found==gold,
                                 unsupported=not valid and found is not None)
    return scored

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

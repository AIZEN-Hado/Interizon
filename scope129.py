"""Controlled tests where source stance changes, while entities and dates stay fixed."""
import json,random,re
from collections import Counter
from datetime import datetime
from dates124 import propose
from relative125 import relative

SEEDS=(12907,12913,12931,12953)
VERBS=('fixed','repaired','cleaned','installed','replaced','polished')
FORBID=re.compile(r"""["“”]|\b(?:not|never|said|told|would|might|planning|if|quote)\b""",re.I)
DIRECT=re.compile(r'^user:\s*i\s+(?:fixed|repaired|cleaned|installed|replaced|polished)\b',re.I)

def filtered(rows):
    return [(sid,text) for sid,text in rows if DIRECT.search(text) and not FORBID.search(text)]

def trial():
    metrics={}
    anchor=datetime(2023,4,25)
    dates={'a':anchor,'b':anchor}
    for seed in SEEDS:
        rng=random.Random(seed)
        for i in range(48):
            a,b=rng.sample(range(1,20),2)
            v=rng.choice(VERBS)
            query=('first','flute','trumpet')
            layout=('direct','negated','quoted','hypothetical')[i%4]
            if layout=='direct':
                text=f'user: I {v} the flute on April {a}.'
            elif layout=='negated':
                text=f'user: I did not repair the flute on April {a}.'
            elif layout=='quoted':
                text=f'user: My brother said "I {v} the flute on April {a}."'
            else:
                text=f'user: If I had repaired the flute on April {a}, I could have sold it.'
            rows=[('a',text),('b',f'user: I {v} the trumpet on April {b}.')]
            rng.shuffle(rows)
            gold=int(b<a) if layout=='direct' else None
            for method,selected in [('prior',rows),('scoped',filtered(rows))]:
                result=propose(query,selected,dates,extract=relative)
                answer=result[0] if result else None
                stats=metrics.setdefault(method,{}).setdefault(layout,Counter())
                stats.update(n=1,exact=answer==gold,emitted=result is not None,
                             unsupported=gold is None and result is not None)
                if result:assert {ref[0] for ref in result[1]}=={'a','b'}
    return metrics

if __name__=='__main__':
    print(json.dumps(trial(),indent=2))

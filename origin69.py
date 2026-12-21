import json
import re
from collections import Counter
from local68 import local, context, evaluate
QUOTES = [
    '{other} told {actor}, “I {verb} {target}”',
    '“I {verb} {target},” {other} told {actor}',
    '{other} said to {actor}, “I {verb} {target}”',
    '“I {verb} {target},” said {other} to {actor}',
    '{other} wrote to {actor}, “I {verb} {target}”',
    'In a message to {actor}, {other} declared, “I {verb} {target}”',
]
FRESH = [
    ('I {verb} {target}. I withdraw that statement',False),
    ('I withdraw that statement. I {verb} {target}',True),
    ('I {verb} {target}. Forget what I just said',False),
    ('Forget what I just said. I {verb} {target}',True),
    ('I {verb} {target}. That was a joke',False),
    ('That was a joke. I {verb} {target}',True),
    ('I {verb} {target}. I meant the opposite',False),
    ('I meant the opposite. I {verb} {target}',True),
]
def audit(fn,quotes=QUOTES,fresh=FRESH):
    sources = Counter()
    for template in quotes:
        for actor,other in [('Ada','Ben'),('Ben','Ada')]:
            text=template.format(actor=actor,other=other,verb='like',target='tea')
            origin,status=fn(text,actor,text.index('I like'))
            sources['correct' if (origin,status)==(other,'report') else 'wrong']+=1
    return dict(origin=sources,quotes=evaluate([(s,False) for s in quotes],fn),
                cancellation=evaluate(fresh,fn))
if __name__=='__main__':
    print(json.dumps({fn.__name__:audit(fn) for fn in (context,local)},indent=2))

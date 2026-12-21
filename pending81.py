import json,re
from predicate80 import parsed,FRESH
from mentions78 import test

def cautious(actor,text,parser=parsed):
    for lo,hi,key,sign,kind,origin in parser(actor,text):
        if kind=='direct':
            prefix=re.split(r'[.!?;]',text[:lo])[-1].strip()
            simple=re.fullmatch(r'I (?:like|hate)\s*[“«"]?',prefix,re.I)
            after=re.match(r'^[”»"]?[.!?;]\s+([^.!?;]+)',text[hi:])
            if not simple or (after and len(after[1].split())<=4):
                kind='pending'
        yield lo,hi,key,sign,kind,origin

TRIAL=[
    ('{b} suspects I like {k}.','old'),
    ('{b} has a theory that I like {k}.','old'),
    ('I like {k}. Ignore that.','old'),
    ('I like {k}. I was joking.','old'),
    ('Actually, I like {k}.','new'),
    ('I like {k}. It tastes good.','new'),
    ('I like {k}.','new'),
    ('I like {k} for breakfast.','new'),
]

if __name__=='__main__':
    print(json.dumps({f.__name__:[test(group,f) for group in (FRESH,TRIAL)] for f in (parsed,cautious)}))

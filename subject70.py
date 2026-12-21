import json
import re
from origin69 import audit
from local68 import local

VERB = r'(?:told|said|wrote|declared|replied|claimed|asked|explained|announced)'
BEFORE = re.compile(r'\b([A-Z][a-z]+|I)\s+'+VERB+r'\b')
AFTER = re.compile(r'\b'+VERB+r'\s+([A-Z][a-z]+|I)\b')
CORRECTION = re.compile(r'[.!?]\s+(?:I withdraw that statement|forget what I just said|that was a joke|I meant the opposite)\b',re.I)

def subject(text,actor,start):
    s=text.replace('“','"').replace('”','"')
    if s[:start].count('"')%2:
        left=s.rfind('"',0,start)
        right=s.find('"',start)
        before=re.split(r'[.!?;]',s[:left])[-1]
        after=re.split(r'[.!?;]',s[right+1:])[0] if right>=0 else ''
        names=set()
        for fragment in (before,after):
            for pattern in (BEFORE,AFTER):
                for name in pattern.findall(fragment):
                    names.add(actor if name=='I' else name)
        return next(iter(names)) if len(names)==1 else '?','report'
    first_stop=re.search(r'[.!?]',s[start:])
    if first_stop and CORRECTION.match(s,start+first_stop.start()):
        return actor,'cancel'
    return local(text,actor,start)

QUOTES70=[
    'To {actor}, {other} explained, “I {verb} {target}.”',
    '“I {verb} {target},” replied {other}.',
    'After lunch {other} announced: “I {verb} {target}.”',
    '“I {verb} {target},” {other} whispered to {actor}.',
    '{actor} laughed. {other} stated, “I {verb} {target}.”',
    '{actor} listened as {other} said, “I {verb} {target}.”',
]
FRESH70=[
    ('I {verb} {target}! I withdraw that statement.',False),
    ('I withdraw that statement! I {verb} {target}.',True),
    ('I {verb} {target}. Strike that.',False),
    ('Strike that. I {verb} {target}.',True),
    ('I {verb} {target}; that was a joke.',False),
    ('That was a joke; I {verb} {target}.',True),
    ('I {verb} {target}. Disregard the previous sentence.',False),
    ('Disregard the previous sentence. I {verb} {target}.',True),
]
if __name__=='__main__':
    print(json.dumps(dict(dev=audit(subject),fresh=audit(subject,QUOTES70,FRESH70),
                          control=audit(local,QUOTES70,FRESH70)),indent=2))

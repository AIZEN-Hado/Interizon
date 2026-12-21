import re,json
from mentions78 import test,CASES
from shift79 import SHIFT

PATTERN=re.compile(r'\bI (like|hate) "?([\w]+)',re.I)
MARKS=str.maketrans({c:'"' for c in '“”‘’«»'})
EMBEDDED=re.compile(r'\b(?:said|thinks?|believes?|claims?|says|reported|assumes?)(?: that)?\s*$',re.I)
SELF=re.compile(r'\bmy (?:answer|response|position) is\s*$',re.I)
REVOKE=re.compile(r'^"?\s*[.!?;]\s*(?:scratch that|I take that back|I withdraw that)\b',re.I)

def parsed(actor,raw):
    text=raw.translate(MARKS)
    for m in PATTERN.finditer(text):
        target=m[2].casefold()
        if target in {'a','an','the','to','my','your','his','her','their','its','this','that','these','those','some','any','it','them','him','me','you'}:
            continue
        if re.match(r"[‐‑–’'-]\w|\.\d",text[m.end():]):
            continue
        before=text[:m.start()]
        inside=before.count('"')%2
        recent=before[:before.rfind('"')] if inside else before
        kind='direct'
        if inside and not SELF.search(recent):
            kind='quote'
        elif EMBEDDED.search(recent):
            kind='quote'
        elif re.search(r'\b(maybe|perhaps|suppose)\s*$',recent,re.I):
            kind='pending'
        elif REVOKE.match(text[m.end():]):
            kind='cancel'
        yield (*m.span(2),m[2].lower(),1 if m[1].lower()=='like' else 2,
               kind,'?' if kind=='quote' else actor)

FRESH=[
    ('{b} believes that I like {k}.','old'),
    ('«I like {k}», {b} remarked.','old'),
    ('{b} is convinced I like {k}.','old'),
    ('I like {k}. Strike that.','old'),
    ('My position is “I like {k}”.','new'),
    ('I like «{k}».','new'),
    ('I like {k}. {b} thinks I hate {k}.','new'),
    ('Suppose I like {k}.','conflict'),
]
if __name__=='__main__':
    print(json.dumps({name:test(rows,parsed) for name,rows in
                      [('base',CASES),('shift',SHIFT),('fresh',FRESH)]}))

import re,json
from subject71 import preferred,NEW,UNKNOWN,measure,ACTION
from subject70 import subject
NAME=r'([A-Z][a-z]+|I)'
PRE=re.compile(r'\b'+NAME+r'\s+'+ACTION+r'(?:\s+(?:to )?[A-Z][a-z]+)?\s*[:,]?\s*$')
POST=re.compile(r'^\s*[,—-]?\s*(?:'+NAME+r'\s+'+ACTION+r'|'+ACTION+r'\s+'+NAME+r')\b')
def adjacent(text,actor,start):
    s=text.replace('“','"').replace('”','"')
    if s[:start].count('"')%2==0:
        return subject(text,actor,start)
    left=s.rfind('"',0,start)
    right=s.find('"',start)
    matches=[PRE.search(s[:left]),POST.search(s[right+1:]) if right>=0 else None]
    names={actor if n=='I' else n for m in matches if m for n in m.groups() if n}
    return (next(iter(names)) if len(names)==1 else '?'),'report'

ANON=[
    '{other} nodded while the announcer repeated, “I like tea.”',
    'Someone told {other}, “I like tea.”',
    '“I like tea,” a visitor explained to {other}.',
    '“I like tea,” {other} noticed on a sign.',
]
KNOWN=[
    '“I like tea,” {other} asserted.',
    '{other} protested to {actor}, “I like tea.”',
    '“I like tea,” repeated {other}.',
    '{other} admitted quietly, “I like tea.”',
]
if __name__=='__main__':
    for f in (preferred,adjacent):
        for text in ('I told Ben, “I like tea.”','“I like tea,” I replied.'):
            assert f(text,'Ada',text.index('I like'))==('Ada','report')
    print(json.dumps({f.__name__:[measure(f,NEW),measure(f,UNKNOWN,True),
                      measure(f,KNOWN),measure(f,ANON,True)] for f in [preferred,adjacent]}))

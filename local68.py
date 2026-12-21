import re
import json
from clause66 import context, evaluate, DEV
from paired67 import REPORTS, CANCEL

BREAK = re.compile(r'[.!?;]\s+|,?\s+(?:but|yet|and)\s+',re.I)
RETRACT = re.compile(r'^(?:I )?(?:take that back|scratch that|cancel that|retract that)\b',re.I)

def local(text,actor,start,attach=True):
    normalized = text.replace('“','"').replace('”','"')
    left = 0
    right = len(text)
    rest = ''
    for marker in BREAK.finditer(normalized):
        if normalized[:marker.start()].count('"')%2:
            continue
        if marker.end()<=start:
            left = marker.end()
        elif marker.start()>=start:
            right = marker.start()
            rest = normalized[marker.end():]
            break
    piece = normalized[left:right]
    if attach and RETRACT.match(rest):
        return actor,'cancel'
    return context(piece,actor,start-left)

def split_only(text,actor,start):
    return local(text,actor,start,False)

def study(groups):
    return {fn.__name__:[evaluate(group,fn) for group in groups]
            for fn in (context,split_only,local)}

if __name__=='__main__':
    print(json.dumps(study([DEV,REPORTS,CANCEL]),indent=2))

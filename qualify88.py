import re
import json
import tempfile
from collections import Counter
from pathlib import Path
from clarify82 import Clarified
from select87 import candidates,choose,exact,nearest,lexical

SELECTOR=re.compile(r'(?:(positive|negative) )?(\w+)(?: in message #(\d+))?\.?',re.I)

def qualified(query,rows,budget=4):
    query=query.strip()
    if query.startswith('#'):
        return exact(query,rows,budget)
    match=SELECTOR.fullmatch(query)
    if not match:
        return None
    polarity,target,event=match.groups()
    expected={'positive':1,'negative':2}.get((polarity or '').lower())
    matches=[c for c in rows if c.target==target.casefold()
             and (event is None or c.event==int(event))
             and (expected is None or c.sign==expected)]
    return matches[0] if len(matches)==1 and matches[0] in rows[:budget] else None

def indexed(db,actor,time,known,query,budget=4):
    match=SELECTOR.fullmatch(query.strip())
    if not match:
        return exact(query,candidates(db,actor,time,known),budget)
    polarity,target,event=match.groups()
    sign={'positive':1,'negative':2}.get((polarity or '').lower())
    subset=candidates(db,actor,time,known,target=target.casefold(),
                      sign=sign,event=int(event) if event is not None else None)
    return qualified(query,subset,budget)

def run():
    scores={}
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'data'
        db=Clarified(path)
        earlier=db.write('Ada',1,'Maybe I like tea.')
        raw='Maybe I hate tea. Maybe I like tea. Maybe I like rice.'
        current=db.write('Ada',2,raw)
        other=db.write('Ben',3,'Maybe I like tea.')
        probes=[
            ('negative tea',(current,13)),('positive tea',None),
            (f'positive tea in message #{current}',(current,31)),
            (f'tea in message #{earlier}',(earlier,13)),
            (f'tea in message #{current}',None),
            (f'tea in message #{other}',None),
            (f'#{current}@31',(current,31)),
            ('tea',None),('rice.',(current,49)),
            ('I mean something other than rice',None),
            ('Not rice',None),('“rice”',None),
            ('rice or tea',None),('negative rice',None),
            ('do not select rice',None),('yes, confirm rice',None),
        ]
        db.db.close()
        db=Clarified(path)
        rows=candidates(db,'Ada',3,other)
        for q,gold in probes:
            for method in (choose,nearest,lexical,qualified):
                item=method(q,rows)
                got=item.ref if item else None
                tag='correct' if got==gold and gold else 'withheld' if got==gold else 'missed' if not got else 'wrong'
                scores.setdefault(method.__name__,Counter())[tag]+=1
        db.db.close()
    return scores

if __name__=='__main__':print(json.dumps(run()))

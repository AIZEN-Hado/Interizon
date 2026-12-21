"""Pending-mention candidates and matched-budget selection controls."""
from dataclasses import dataclass
import math
import re

@dataclass(frozen=True)
class Candidate:
    event: int
    offset: int
    target: str
    sign: int
    time: int
    text: str

    @property
    def ref(self):
        return self.event,self.offset

def candidates(db,actor,time,known,*,target=None,sign=None,event=None):
    rows=db.db.execute("""WITH active AS (
        SELECT id,t,raw FROM journal j
        WHERE actor=:actor AND t<=:time AND id<=:known
        AND NOT EXISTS(SELECT 1 FROM journal w WHERE w.retract=j.id AND w.id<=:known AND w.t<=:time)
    )
    SELECT m.event,m.lo,m.target,m.sign,a.t,a.raw
    FROM mention m JOIN active a ON m.event=a.id
    WHERE m.kind='pending' AND (:target IS NULL OR m.target=:target)
    AND (:sign IS NULL OR m.sign=:sign) AND (:event IS NULL OR m.event=:event)
    AND COALESCE((
        SELECT r.decision FROM clarification r JOIN active ca ON ca.id=r.event
        WHERE r.ref=m.event AND r.lo=m.lo ORDER BY ca.t DESC,ca.id DESC LIMIT 1
    ),'pending')='pending' ORDER BY a.t DESC,a.id DESC,m.lo DESC""",
    dict(actor=actor,time=time,known=known,target=target,sign=sign,event=event))
    return [Candidate(*row) for row in rows]

def words(s):
    return re.findall(r'\w+',s.casefold())

def exact(query,rows,budget=4):
    match=re.fullmatch(r'#(\d+)@(\d+)',query.strip())
    if not match:
        return None
    ref=tuple(map(int,match.groups()))
    return next((c for c in rows if c.ref==ref),None)

def unique(query,rows,budget=4):
    """Reject targets that collide anywhere in the visible candidate metadata."""
    terms=set(words(query))
    matches=[c for c in rows if c.target in terms]
    return matches[0] if len(matches)==1 and matches[0] in rows[:budget] else None

def nearest(query,rows,budget=4):
    terms=set(words(query))
    window=rows[:budget]
    return next((c for c in window if c.target in terms),window[0] if window else None)

def lexical(query,rows,budget=4):
    window=rows[:budget]
    docs=[words(c.text) for c in window]
    features=set(words(query))
    if not docs:
        return None
    avg=sum(map(len,docs))/len(docs)
    def rank(doc):
        total=0
        for term in features:
            tf=doc.count(term)
            if tf:
                df=sum(term in d for d in docs)
                total+=math.log((len(docs)+1)/(df+.5))*2.2*tf/(tf+1.2*(.25+.75*len(doc)/avg))
        return total
    return max(zip(docs,window),key=lambda item:rank(item[0]))[1]

def choose(query,rows,budget=4):
    if '#' in query or '@' in query:
        return exact(query,rows,budget)
    return unique(query,rows,budget)

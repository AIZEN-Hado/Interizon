"""Scope-preserving extraction for the explicit-item aggregation slice."""
from collections import Counter
import json
import random
import re
from typing import NamedTuple

from numeric127 import amounts
from proof_memory import ProofMemory
from scopes147 import OTHER_CURRENCY

SEEDS=(14817,14833,14851,14869)
ASSERTED=re.compile(r'\b(?:paid|spent|cost(?:ed)?|bought|purchased|invested)\b',re.I)
NONFACT=re.compile(r'\b(?:didn.t|not|might|could|would|if|quote|budget|'
                   r'plan(?:ned|ning)?|about|around|roughly|approximately)\b',re.I)
SENTENCE=re.compile(r'(?<=[.!?])\s+|;\s*')
SCENARIOS=('clear','revision','conflict','missing','other_owner','open_scope',
           'possible','currency','negated','duplicate','future')

class Note(NamedTuple):
    owner: str
    tick: int
    text: str

def mention(text,labels):
    return tuple(label for label in labels if re.search(
        r'(?<!\w)'+re.escape(label)+r'(?!\w)',text,re.I))

QUOTED=re.compile(r'"[^"]*"|“[^”]*”')
QUOTE_MARKS=frozenset('"“”')
FIRST_SPEND=re.compile(r"(?:Actually, )?I (?:paid|spent|bought|purchased|invested)\b",re.I)
COST_ME=re.compile(r"(?:it|that|the [^,.;:!?]+?) cost(?:ed)? me\b",re.I)
ATTRIBUTION=re.compile(r"\b(?:who|which|claimed|said|told|reported|because)\b",re.I)


def unquoted(text):
    """Use quotes as hard discourse boundaries, rejecting unmatched delimiters."""
    pieces=QUOTED.split(text)
    if any(QUOTE_MARKS.intersection(piece) for piece in pieces):
        return ()
    return pieces

def result(labels,notes,cutoff,method):
    bounded=notes[:4]
    if method=='unscoped':
        values=[v for n in bounded if n.tick<=cutoff for v in amounts(n.text)]
        return int(sum(values)*100) if values else None
    memory=ProofMemory(':memory:')
    events=[]
    if labels is not None:
        events.append(('owner','basket','',0,labels))
    for note in bounded:
        if note.tick>cutoff or note.owner!='owner':
            continue
        if method=='quote_abstain' and QUOTE_MARKS.intersection(note.text):
            continue
        segments=unquoted(note.text) if method in ('quote_scoped','actor','actor_no_carry') else (note.text,)
        statements=[part.strip() for chunk in segments
                    for part in [*SENTENCE.split(chunk),'']]
        prior=()
        for s in statements:
            linked=mention(s,labels or ())
            value=amounts(s)
            admissible=(len(value)==1 and ASSERTED.search(s) and not
                        (NONFACT.search(s) or OTHER_CURRENCY.search(s) or s.endswith('?')))
            if method in ('actor','actor_no_carry'):
                admissible = admissible and bool(FIRST_SPEND.match(s) or COST_ME.match(s)) \
                    and not ATTRIBUTION.search(s)
            if admissible:
                eligible=linked
                if (method in ('bind','guarded','quote_abstain','quote_scoped','actor') and not linked and len(prior)==1 and
                        re.match(r"(?:it|that)\s+(?:cost(?:ed)?|came|set)\b",s,re.I)):
                    eligible=prior
                if len(eligible)==1:
                    events.append(('owner','basket',eligible[0],note.tick,int(value[0]*100)))
            prior=linked if len(linked)==1 and not NONFACT.search(s) else ()
            if method in ('guarded','quote_abstain','quote_scoped','actor','actor_no_carry') and prior and not re.fullmatch(
                    r"(?:I (?:brought home|picked up|received) the "+re.escape(prior[0])+
                    r"|The "+re.escape(prior[0])+r" (?:from the shop )?arrived)[.!]",
                    s,re.I):
                prior=()
    try:
        memory.append(events)
        return memory.total('owner','basket',effective=cutoff).value
    finally:
        memory.close()

OBJECTS=('book cover','ink stamp','phone stand','tool pouch','desk fan',
         'tackle box','bike pump','tea tin','plant tray','print frame')

def cases(seed):
    rng=random.Random(seed)
    for i in range(132):
        left,right=rng.sample(OBJECTS,2)
        first,second=rng.randrange(10,75),rng.randrange(75,179)
        case=SCENARIOS[i%len(SCENARIOS)]
        direct=f'I paid ${first} for the {left}.'
        linked=f'I brought home the {right}. It cost me ${second}.'
        if (i//len(SCENARIOS))%3==1:
            linked=f'I spent ${second} on the {right}.'
        if (i//len(SCENARIOS))%3==2:
            linked=f'The {right} from the shop arrived. That cost ${second}.'
        notes=[Note('owner',1,direct),Note('owner',2,linked)]
        labels=[left,right]
        expected=100*(first+second)
        if case in ('revision','future'):
            t=4 if case=='revision' else 20
            notes.append(Note('owner',t,f'The {left} costed me ${first+8}.'))
            expected+=800 if case=='revision' else 0
        if case=='conflict':
            notes.append(Note('owner',2,f'I paid ${second+8} for the {right}.'))
            expected=None
        if case=='duplicate':
            notes.append(Note('owner',2,linked))
        if case=='missing':
            notes.pop()
            expected=None
        if case=='other_owner':
            notes[1]=Note('someone else',2,linked)
            expected=None
        if case=='open_scope':
            labels=None
            expected=None
        if case in ('possible','currency','negated'):
            bad={'possible':f'I might pay ${second} for the {right}.',
                 'currency':f'I paid CAD ${second} for the {right}.',
                 'negated':f'I did not pay ${second} for the {right}.'}
            notes[1]=Note('owner',2,bad[case])
            expected=None
        notes.append(Note('owner',5,'I paid $240 for a guitar.'))
        rng.shuffle(notes)
        assert len(notes)<=4
        yield case,labels,notes,8,expected

def run():
    scores={}
    for seed in SEEDS:
        for name,labels,notes,cutoff,expected in cases(seed):
            for method in ('unscoped','sentence','bind'):
                actual=result(labels,notes,cutoff,method)
                counts=scores.setdefault(method,{}).setdefault(name,Counter())
                counts.update(n=1,exact=actual==expected,
                              resolved=expected is not None and actual==expected,
                              unsupported=expected is None and actual is not None,
                              wrong=expected is not None and actual is not None and actual!=expected)
    return scores

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

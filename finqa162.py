"""Predict arithmetic and bind explicitly requested periods to table cells."""
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal,InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from finqa158 import CAP,Dense,assess,docs,execute,number,program,ranked
from long120 import terms

SEED=16223
COUNT=48
YEAR=re.compile(r'\b(?:19|20)\d\d\b')
NUMBER=re.compile(r'^\s*\$?\s*([-+]?\d[\d,]*(?:\.\d+)?%?)\s*$')
STOP=set("""what was were is are a the in at of from to by and did do
     how much between for total sum combined change difference increase
     decrease years year amount during fiscal cost costs""".split())

def route(question):
    q=question.casefold()
    years=tuple(dict.fromkeys(YEAR.findall(q)))
    if len(years)!=2 or re.search(r'percent|ratio|average|how many times|per share|growth rate',q):
        return None
    if re.search(r'\b(?:combined|sum)\b',q):
        op='sum'
    elif re.search(r'\bdifference\b',q):
        op='absolute'
    elif ('from' in q and ' to ' in q and re.search(r'\b(?:increase|decrease|change)\b',q)):
        op='decrease' if 'decrease' in q else 'increase'
    else:
        return None
    return op,years

def sample(data):
    used={r['id'] for n in (158,159,160,161) for r in
          json.loads(Path(__file__).with_name(f'finqa{n}.json').read_text())}
    chosen=[c for c in sorted(data,key=lambda x:sha256(
         f'{SEED}:{x["id"]}'.encode()).digest()) if c['id'] not in used and route(c['qa']['question'])]
    return chosen[:COUNT]

@dataclass(frozen=True)
class Cell:
    doc:str
    year:str
    metric:tuple
    label:str
    value:Decimal

def entries(case,selected):
    h,*body=case['table']
    valid={r.ident:r.text for r in selected}
    for i,row in enumerate(body,1):
        sid=f'table_{i}'
        if sid not in valid:
            continue
        row_name=str(row[0])
        for j,(header,amount) in enumerate(zip(h[1:],row[1:]),1):
            cell=NUMBER.fullmatch(str(amount))
            fragment=' '.join(f'{header}: {amount}'.split())
            if not cell or fragment not in valid[sid]:
                continue
            hy=set(YEAR.findall(str(header)))
            ry=set(YEAR.findall(row_name))
            if len(hy)==1 and not ry:
                yield Cell(sid,next(iter(hy)),('row',i),row_name,number(cell[1]))
            if len(ry)==1 and not hy:
                yield Cell(sid,next(iter(ry)),('column',j),str(header),number(cell[1]))

def keywords(s):
    return set(terms(s))-STOP-set(YEAR.findall(s))

def compute(op,a,b):
    if op=='sum':
        return a+b
    if op=='absolute':
        return abs(b-a)
    return a-b if op=='decrease' else b-a

def pick(cells,query,method):
    op,years=route(query)
    q=keywords(query)
    def grade(c):
        return len(q&keywords(c.label))/max(1,len(q))
    left=[c for c in cells if c.year==years[0]]
    right=[c for c in cells if c.year==years[1]]
    if not left or not right:
        return None
    if method=='heuristic':
        selected=max(left,key=grade),max(right,key=grade)
    else:
        pairs=[(a,b) for a in left for b in right if a.metric==b.metric
               and min(grade(a),grade(b))>=.33]
        if not pairs:
            return None
        best=max(grade(a)+grade(b) for a,b in pairs)
        ties=[(a,b) for a,b in pairs if grade(a)+grade(b)==best]
        if len({(a.value,b.value) for a,b in ties})!=1:
            return None
        selected=ties[0]
    a,b=selected
    return compute(op,a.value,b.value),[a.doc,b.doc],[str(a.value),str(b.value)]

def label(case):
    try:
        return Decimal(str(case['qa']['exe_ans']))
    except InvalidOperation:
        return None

def score(case,selected):
    q=case['qa']['question']
    expected=label(case)
    target=set(case['qa']['gold_inds'])
    cells=list(entries(case,selected))
    out={}
    for arm in ('heuristic','strict'):
        chosen=pick(cells,q,arm)
        got=chosen[0] if chosen else None
        out[arm]=dict(emitted=got is not None,exact=got is not None and expected is not None
                      and abs(got-expected)<Decimal('.00001'),refs=chosen[1] if chosen else [],
                      operand_values=chosen[2] if chosen else [],
                      all_annotated=bool(chosen) and target<=set(chosen[1]))
    return out

def run(data,dense):
    rows=[]
    for c in sample(data):
        variants=ranked(c['qa']['question'],docs(c),dense)
        target=set(c['qa']['gold_inds'])
        variants['annotated']=[d for d in docs(c) if d.ident in target][:CAP]
        oracle={m:0 for m in variants}
        if program(c['qa']['program']) and label(c) is not None:
            oracle=assess(c,variants)['results']
        rows.append(dict(id=c['id'],reference_numeric=label(c) is not None,
                         observed={m:score(c,d) for m,d in variants.items()},oracle=oracle))
    return rows

if __name__=='__main__':
    print(json.dumps(run(json.loads(Path(sys.argv[1]).read_text()),Dense(sys.argv[2])),indent=2))

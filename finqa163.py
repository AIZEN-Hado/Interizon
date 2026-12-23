"""Extend signed arithmetic and test transfer across disjoint report pages."""
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from finqa158 import CAP,Dense,assess,docs,number,program,ranked
from finqa162 import Cell,NUMBER,YEAR,entries,keywords,label,route,compute

SEED=16343
N=48
PERCENT=re.compile(r'\b(?:percentage|percent(?:age)?|%)\b')
BEARING=re.compile(r'\b(?:increase|decrease|change|growth)\b')
NEGATIVE=re.compile(r'^\s*\$?\s*\(\s*(\d[\d,]*(?:\.\d+)?)\s*\)\s*$')
MIRRORED=re.compile(r'^\s*\$?\s*(-\d[\d,]*(?:\.\d+)?)\s*\(\s*(\d[\d,]*(?:\.\d+)?)\s*\)\s*$')

def route_extended(query):
    q=query.casefold()
    target=tuple(dict.fromkeys(YEAR.findall(q)))
    if len(target)==2 and PERCENT.search(q) and BEARING.search(q) and 'from' in q and ' to ' in q:
        return ('pct_decrease' if 'decrease' in q else 'pct_change'),target
    return route(q)

def page(ident):
    return ident.rsplit('-',1)[0]

def sample(data):
    used={page(r['id']) for n in range(158,163) for r in
          json.loads(Path(__file__).with_name(f'finqa{n}.json').read_text())}
    out=[]
    for x in sorted(data,key=lambda r:sha256(f'{SEED}:{r["id"]}'.encode()).digest()):
        p=page(x['id'])
        if p not in used and route_extended(x['qa']['question']):
            out.append(x)
            used.add(p)
            if len(out)==N:
                break
    return out

def scalar(text):
    if m:=NUMBER.fullmatch(str(text)):
        return number(m[1])
    if m:=NEGATIVE.fullmatch(str(text)):
        return -number(m[1])
    if m:=MIRRORED.fullmatch(str(text)):
        if number(m[1])==-number(m[2]):
            return number(m[1])
    return None

def signed_entries(case,selected):
    h,*body=case['table']
    spans={r.ident:r.text for r in selected}
    for i,row in enumerate(body,1):
        sid=f'table_{i}'
        if sid not in spans:
            continue
        row_label=str(row[0])
        ry=set(YEAR.findall(row_label))
        for j,(col,raw) in enumerate(zip(h[1:],row[1:]),1):
            fragment=' '.join(f'{col}: {raw}'.split())
            if fragment not in spans[sid] or (value:=scalar(raw)) is None:
                continue
            hy=set(YEAR.findall(str(col)))
            if len(hy)==1 and not ry:
                yield Cell(sid,next(iter(hy)),('row',i),row_label,value)
            if len(ry)==1 and not hy:
                yield Cell(sid,next(iter(ry)),('column',j),str(col),value)

def solve(case,ds,cells,match):
    q=case['qa']['question']
    operation,years=route_extended(q)
    qwords=keywords(q)-{'percentage','percent','growth'}
    def rel(c):
        return len(qwords&keywords(c.label))/max(1,len(qwords))
    left=[c for c in cells if c.year==years[0]]
    right=[c for c in cells if c.year==years[1]]
    if not left or not right:
        return None
    pairs=[(a,b) for a in left for b in right
           if (not match or (a.metric==b.metric and min(rel(a),rel(b))>=.25))]
    if not pairs:
        return None
    best=max(rel(a)+rel(b) for a,b in pairs)
    tied=[(a,b) for a,b in pairs if rel(a)+rel(b)==best]
    if match and len({(a.value,b.value) for a,b in tied})!=1:
        return None
    a,b=tied[0]
    if operation.startswith('pct'):
        if not a.value:
            return None
        diff=a.value-b.value if operation=='pct_decrease' else b.value-a.value
        result=diff/a.value
    else:
        result=compute(operation,a.value,b.value)
    return result,[a.doc,b.doc]

def run(data,dense):
    scored=[]
    for case in sample(data):
        target=set(case['qa']['gold_inds'])
        pool=docs(case)
        selected=ranked(case['qa']['question'],pool,dense)
        selected['annotated']=[r for r in pool if r.ident in target][:CAP]
        oracle=assess(case,selected)['results'] if program(case['qa']['program']) and label(case) is not None else {}
        results={}
        for retriever,ds in selected.items():
            base=list(entries(case,ds))
            signed=list(signed_entries(case,ds))
            results[retriever]={}
            for arm,source,strict in [('independent',signed,False),('plain_shared',base,True),('signed_shared',signed,True)]:
                answer=solve(case,ds,source,strict)
                expected=label(case)
                results[retriever][arm]=dict(emitted=answer is not None,
                    exact=answer is not None and expected is not None and abs(answer[0]-expected)<Decimal('.00001'),
                    all_annotated=bool(answer) and target<=set(answer[1]))
        op,_=route_extended(case['qa']['question'])
        scored.append(dict(id=case['id'],operation=op,results=results,oracle=oracle))
    return scored

if __name__=='__main__':
    print(json.dumps(run(json.loads(Path(sys.argv[1]).read_text()),Dense(sys.argv[2])),indent=2))

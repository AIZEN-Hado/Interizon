"""Separately score evidence selection and exact arithmetic on unseen FinQA."""
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import hashlib
import json
from math import log
import operator
from pathlib import Path
import re
import sys

from long120 import Dense, terms

SEED=15841
CAP=4
MAX_WORDS=80
N=16
STEP=re.compile(r'(add|subtract|multiply|divide)\(([^(),]+), ([^(),]+)\)')
LITERAL=re.compile(r'(?<![\w#])[-+]?(?:[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?|\.[0-9]+)%?')
OPS={'add':operator.add,'subtract':operator.sub,
     'multiply':operator.mul,'divide':operator.truediv}

@dataclass(frozen=True)
class Doc:
    ident:str
    text:str

def program(text):
    parts=STEP.findall(text)
    if not parts or ', '.join(f'{op}({a}, {b})' for op,a,b in parts)!=text:
        return ()
    return tuple(parts)

def sample(data):
    partitions={1:[],2:[]}
    for c in sorted(data,key=lambda x:hashlib.sha256(f'{SEED}:{x["id"]}'.encode()).digest()):
        p=program(c['qa']['program'])
        tier=min(2,len(p))
        if tier:
            partitions[tier].append(c)
    assert all(len(p)>=N for p in partitions.values())
    return [case for group in partitions.values() for case in group[:N]]

def docs(case):
    table=case['table']
    rows=[]
    if table:
        head=table[0]
        for j,row in enumerate(table):
            if j==0:
                text='Header '+' | '.join(map(str,row))
            else:
                cells=[f'{name}: {cell}' for name,cell in zip(head[1:],row[1:])]
                text=f'{row[0]} | '+' | '.join(cells)
            rows.append(Doc(f'table_{j}',' '.join(text.split()[:MAX_WORDS])))
    simple=case['pre_text']+case['post_text']
    rows.extend(Doc(f'text_{i}',' '.join(str(text).split()[:MAX_WORDS]))
                for i,text in enumerate(simple) if str(text).strip())
    return rows

def lexical(question,rows):
    query=set(terms(question))
    documents=[Counter(terms(r.text)) for r in rows]
    total=sum(sum(c.values()) for c in documents)
    avg=max(1,total/len(documents))
    weights={t:log((len(rows)+1)/(.5+sum(t in c for c in documents))) for t in sorted(query)}
    return [sum(w*2.2*c[t]/(c[t]+1.2*(.25+.75*sum(c.values())/avg))
                for t,w in weights.items() if t in c) for c in documents]

def ranked(question,rows,dense,extension=None):
    lex=lexical(question,rows)
    all_vec=dense.embed([question]+[r.text for r in rows])
    semantic=all_vec[1:]@all_vec[0]
    left=sorted(range(len(rows)),key=lambda i:(-lex[i],i))
    right=sorted(range(len(rows)),key=lambda i:(-semantic[i],i))
    rank_a={idx:1/(12+j) for j,idx in enumerate(left)}
    rank_b={idx:1/(12+j) for j,idx in enumerate(right)}
    fused=sorted(left,key=lambda i:(-(rank_a[i]+rank_b[i]),i))
    scores={name:[rows[i] for i in order[:CAP]] for name,order in
            [('bm25',left),('dense',right),('fusion',fused)]}
    if extension is not None:
        scores.update(extension(question,rows,right,semantic))
    return scores

def number(token):
    text=token.strip().replace(',','')
    if text.startswith('const_'):
        text=text[6:].replace('m1','-1')
    factor=100 if text.endswith('%') else 1
    return Decimal(text.rstrip('%'))/factor

def execute(steps,observed):
    out=[]
    try:
        for op,*args in steps:
            values=[]
            for arg in args:
                if arg.startswith('#'):
                    i=int(arg[1:])
                    if not 0<=i<len(out):
                        return None
                    value=out[i]
                else:
                    value=number(arg)
                    if observed is not None and not arg.startswith('const_') and value not in observed:
                        return None
                values.append(value)
            out.append(OPS[op](*values))
    except (InvalidOperation,ValueError,ZeroDivisionError,ArithmeticError):
        return None
    return out[-1] if out and out[-1].is_finite() else None

def assess(case,choices):
    label=case['qa']
    expected=Decimal(str(label['exe_ans']))
    target=set(label['gold_inds'])
    steps=program(label['program'])
    output={}
    for method,documents in choices.items():
        assert len(documents)<=CAP and sum(len(r.text.split()) for r in documents)<=CAP*MAX_WORDS
        ids={r.ident for r in documents}
        available={number(t) for d in documents for t in LITERAL.findall(d.text)}
        replay=execute(steps,available)
        key=dict(complete_source=target<=ids,any_source=bool(target&ids),
                 executes=replay is not None,exact=replay is not None and abs(replay-expected)<Decimal('0.00001'),
                 unsupported_surface=replay is not None and not target<=ids)
        output[method]=key
    oracle=execute(steps,None)
    return dict(id=case['id'],source_count=len(target),steps=len(steps),
                gold_replay=oracle is not None and abs(oracle-expected)<Decimal('0.00001'),
                results=output)

def run(data,dense):
    rows=[]
    for case in sample(data):
        pool=docs(case)
        variants=ranked(case['qa']['question'],pool,dense)
        gold=set(case['qa']['gold_inds'])
        variants['annotated']=[r for r in pool if r.ident in gold][:CAP]
        rows.append(assess(case,variants))
    return rows

if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_text())
    assert len(data)==1147 and len({r['id'] for r in data})==1147
    print(json.dumps(run(data,Dense(sys.argv[2])),indent=2))

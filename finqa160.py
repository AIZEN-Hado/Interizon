"""Test schema-specific table evidence ranking with frozen source budget."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from finqa158 import CAP,Dense,assess,docs,program,ranked

SEED=16033
N=24

def sample(data):
    folder=Path(__file__).resolve().parent
    used={row['id'] for name in ('finqa158','finqa159')
          for row in json.loads((folder/f'{name}.json').read_text())}
    strata={1:[],2:[]}
    for case in sorted(data,key=lambda c:sha256(f'{SEED}:{c["id"]}'.encode()).digest()):
        n=min(2,len(program(case['qa']['program'])))
        if n and case['id'] not in used and len(strata[n])<N:
            strata[n].append(case)
    assert all(len(group)==N for group in strata.values())
    return strata[1]+strata[2]

def schema_text(row):
    if row.ident.startswith('text_') or row.ident=='table_0':
        return row.text
    segments=row.text.split(' | ')
    column=[part.split(':',1)[0].strip() for part in segments[1:] if ':' in part]
    joined=', '.join(dict.fromkeys(name for name in column if name))
    return segments[0] if not joined else f'{segments[0]} | columns: {joined}'

def methods(model):
    def evaluate(question,rows,order,similarity):
        c=model.embed([question]+[schema_text(r) for r in rows])
        typed=c[1:]@c[0]
        schema=sorted(range(len(rows)),key=lambda i:(-typed[i],i))
        weighted=.70*similarity+.30*typed
        combined=sorted(range(len(rows)),key=lambda i:(-weighted[i],i))
        return {name:[rows[i] for i in rank[:CAP]] for name,rank in
                [('schema',schema),('schema_mix',combined)]}
    return evaluate

def run(data,dense):
    strategy=methods(dense)
    return [assess(case,ranked(case['qa']['question'],docs(case),dense,strategy))
            for case in sample(data)]

if __name__=='__main__':
    print(json.dumps(run(json.loads(Path(sys.argv[1]).read_text()),Dense(sys.argv[2])),indent=2))

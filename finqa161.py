"""Replicate schema ranking with stronger cheap schema-aware BM25 control."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from finqa158 import CAP,Dense,Doc,assess,docs,lexical,program,ranked
from finqa160 import methods,schema_text

SEED=16143
N=32

def sample(data):
    root=Path(__file__).resolve().parent
    prior={r['id'] for name in ('finqa158','finqa159','finqa160')
           for r in json.loads((root/f'{name}.json').read_text())}
    groups={1:[],2:[]}
    for case in sorted(data,key=lambda c:sha256(f'{SEED}:{c["id"]}'.encode()).digest()):
        n=min(2,len(program(case['qa']['program'])))
        if n and case['id'] not in prior and len(groups[n])<N:
            groups[n].append(case)
    assert all(len(cases)==N for cases in groups.values())
    return groups[1]+groups[2]

def reranker(dense):
    typed=methods(dense)
    def call(question,pool,order,similarity):
        variants=typed(question,pool,order,similarity)
        lex=lexical(question,[Doc(r.ident,schema_text(r)) for r in pool])
        variants['schema_bm25']=[pool[i] for i in sorted(range(len(pool)),
                                                       key=lambda i:(-lex[i],i))[:CAP]]
        return variants
    return call

def run(data,dense):
    chosen=reranker(dense)
    return [assess(case,ranked(case['qa']['question'],docs(case),dense,chosen))
            for case in sample(data)]

if __name__=='__main__':
    print(json.dumps(run(json.loads(Path(sys.argv[1]).read_text()),Dense(sys.argv[2])),indent=2))

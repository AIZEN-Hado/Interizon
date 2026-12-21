import json
import tempfile
from pathlib import Path
from collections import Counter
from journal105 import fixture,replay,RATES

SEEDS=(10613,10631,10657,10663)

def query(actor,key):
    return f'{key} evidence supports disputes'

def run():
    out={}
    with tempfile.TemporaryDirectory() as directory:
        for decoy in (False,True):
            methods=out[str(decoy)]={k:Counter() for k in ('exact','original','strengthened')}
            for seed in SEEDS:
                data=fixture(seed,RATES['stable'])
                for method in methods:
                    rows,_=replay(Path(directory)/f'{seed}-{decoy}-{method}.db',data,
                                  'exact' if method=='exact' else 'bm25',seed,
                                  query=query if method=='strengthened' else None,decoy=decoy)
                    methods[method].update(rows)
    return out

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

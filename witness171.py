"""Validate evidence pairs when a writer commits between materialization steps."""
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from exceptions168 import Interleaved,NoSnapshot,policies
from exceptions169 import check,conflict_receipt
from proof_memory import ProofMemory
from witness170 import frontier,receipt

SEEDS=(17107,17129,17159)

def weak(reader,role,topic,masks,tick):
    seen=[]
    for scope in masks:
        # A continuation repeatedly obtains a new ingestion boundary.
        mark=reader.db.execute('SELECT max(id) FROM event').fetchone()[0]
        r=reader._read(role,str(scope),topic,tick,mark)
        if r is not None and r.payload!='null':
            seen.append(r)
    if len(seen)==2 and seen[0].payload!=seen[1].payload:
        return tuple(sorted(a.ref for a in seen))
    return None

def exercise(path,a,b,before,after,arm):
    writer=ProofMemory(path)
    writer.db.execute('PRAGMA journal_mode=WAL')
    original=[('operator',a,'capacity',1,before[0]),('operator',b,'capacity',1,before[1])]
    revised=[('operator',a,'capacity',2,after[0]),('operator',b,'capacity',2,after[1])]
    format_rows=lambda rows: [(actor,str(m),item,t,v) for actor,m,item,t,v in rows]
    writer.append(format_rows(original))
    key=('operator','capacity',a|b,5)
    old=conflict_receipt(writer.db,*key)[0]
    reader=Interleaved(path)
    reader.steps=0
    reader.trigger=1
    reader.step=lambda:writer.append(format_rows(revised))
    if arm!='transaction':
        reader.db=NoSnapshot(reader.db)
    if arm=='repin':
        decision=weak(reader,key[0],key[1],(a,b),key[3])
    else:
        decision=receipt(reader,*key,None,mode=frontier)
    assert reader.step is None
    reader.close()
    new=conflict_receipt(writer.db,*key)[0]
    writer.close()
    if arm!='repin':
        assert decision==old
        assert decision is None or check(decision,original+revised)
        return Counter(n=1,prewrite=1,witness=decision is not None)
    if decision is None:
        return Counter(n=1,prewrite=old is None,witness=False)
    known=[r[-1] for r in (old,new) if r]
    return Counter(n=1,prewrite=old is not None and decision==old[-1],
                   witness=True,impossible=decision not in known)

def run():
    rows={}
    with TemporaryDirectory() as folder:
        for seed in SEEDS:
            for i,(family,a,b,before,after) in enumerate(policies(seed)):
                for arm in ('transaction','pinned','repin'):
                    p=Path(folder)/f'{seed}-{i}-{arm}'
                    rows.setdefault(arm,{}).setdefault(family,Counter()).update(
                        exercise(p,a,b,before,after,arm))
    return rows

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

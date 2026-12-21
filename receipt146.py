"""Compare incremental maintenance with atomic SQLite cache recomputation."""
from collections import Counter
import json
from pathlib import Path
import random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from proof_memory import ProofMemory, Receipt

class Recomputed:
    def __init__(self,path):
        self.store=ProofMemory(path)
        self.store.db.execute("""CREATE TABLE IF NOT EXISTS cache(
            actor TEXT, scope TEXT, value TEXT, reason TEXT,
            PRIMARY KEY(actor,scope)
        ) WITHOUT ROWID""")

    def append(self,events):
        d=self.store.db
        with d:
            affected=set()
            for event in events:
                self.store._append(*event)
                affected.add(event[:2])
            for actor,scope in sorted(affected):
                seal=self.store._read(actor,scope,'',None,None)
                if seal is None:
                    value,reason=None,'open_scope'
                elif seal.conflict:
                    value,reason=None,'conflicting_manifest'
                else:
                    total=blocked=0
                    for item in json.loads(seal.payload):
                        val,bad=self.store._contribution(self.store._read(actor,scope,item,None,None))
                        total+=val
                        blocked+=bad
                    value,reason=(None,'unresolved_operand') if blocked else (str(total),'resolved')
                d.execute('INSERT OR REPLACE INTO cache VALUES(?,?,?,?)',(actor,scope,value,reason))

    def receipt(self,actor,scope):
        known,value,reason=self.store.db.execute("""
            SELECT mark.known,cache.value,cache.reason
            FROM (SELECT coalesce(max(id),0) AS known FROM event) mark
            LEFT JOIN cache ON cache.actor=? AND cache.scope=?
            """,(actor,scope)).fetchone()
        return Receipt(actor,scope,known,None if value is None else int(value),reason or 'open_scope')

    def close(self):
        self.store.close()

def run(root):
    rng=random.Random(14641)
    keys=[('account',f'case-{i:02}') for i in range(48)]
    items=[f'item-{i:03}' for i in range(72)]
    warm=[(*key,'',0,items) for key in keys]+[
          (*key,item,1,rng.randrange(100,5000)) for key in keys for item in items]
    edits=[]
    for tick in range(2,1802):
        key=rng.choice(keys)
        item=rng.choice(items)
        edits.append((*key,item,tick,rng.randrange(100,5000)))
        if tick%70==0:
            edits.append((*key,item,tick,None))
        if tick%180==0:
            edits.append((*key,'',tick,items[:-3] if tick%360 else items))
    outputs={}
    for batch in (1,32):
        snapshots=[]
        for rollup in (False,True):
            path=root/f'receipt-{batch}-{rollup}'
            db=ProofMemory(path,rollup=True) if rollup else Recomputed(path)
            db.append(warm)
            writes=[]
            reads=[]
            states=[]
            for start in range(0,len(edits),batch):
                change=edits[start:start+batch]
                when=perf_counter_ns()
                db.append(change)
                writes.append(perf_counter_ns()-when)
                actor,scope=change[-1][:2]
                when=perf_counter_ns()
                states.append(db.receipt(actor,scope))
                reads.append(perf_counter_ns()-when)
            db.close()
            snapshots.append(states)
            outputs[f'{batch}-{rollup}']=dict(
                n=len(reads),write_batch_us=round(median(writes)/1e3,3),
                total_write_ms=round(sum(writes)/1e6,3),
                read_us=round(median(reads)/1e3,3),bytes=path.stat().st_size,
                reason=dict(Counter(r.reason for r in states)))
        assert snapshots[0]==snapshots[1]
    return outputs

if __name__=='__main__':
    with TemporaryDirectory() as location:
        print(json.dumps(run(Path(location)),indent=2))

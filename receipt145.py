"""Replay correctness and withheld high-fanout receipt performance."""
import json
import random
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from proof_bench import fixture,oracle
from proof_memory import ProofMemory

def verify(root):
    checked=0
    for seed in (14509,14527,14533,14557):
        rows,queries=fixture(seed)
        path=root/f'rollup-{seed}'
        mem=ProofMemory(path,rollup=True)
        saved=[]
        for start in range(0,len(rows),13):
            mem.append(rows[start:start+13])
            if start%52==0:
                for key in sorted({key for key,_,_ in queries}):
                    saved.append(mem.receipt(*key))
        try:
            mem.append([('payer','bad','',1,['cost']),('payer','bad','cost',1,-1)])
        except ValueError:
            pass
        else:
            raise AssertionError('invalid aggregate batch did not roll back')
        assert mem.receipt('payer','bad').reason=='open_scope'
        mem.close()
        mem=ProofMemory(path,rollup=True)
        for receipt in saved:
            expanded=mem.expand(receipt)
            assert (expanded.value,expanded.reason,expanded.refs)==oracle(
                rows,(receipt.actor,receipt.scope),None,receipt.known)
            checked+=1
        mem.close()
    return checked

def bench(root):
    rng=random.Random(14593)
    scopes=[f'job-{j}' for j in range(64)]
    events=[]
    for scope in scopes:
        members=[f'line-{i:03}' for i in range(64)]
        events.append(('actor',scope,'',0,members))
        events.extend(('actor',scope,item,1,rng.randrange(50,4000)) for item in members)
        events.extend(('actor',scope,rng.choice(members),t,rng.randrange(50,4000))
                      for t in range(2,162))
    rng.shuffle(events)
    queries=[rng.choice(scopes) for _ in range(960)]
    stats={}
    for rollup in (False,True):
        path=root/str(rollup)
        db=ProofMemory(path,rollup=rollup)
        start=perf_counter_ns()
        db.append(events)
        write=perf_counter_ns()-start
        samples=[]
        values=[]
        expand=[]
        for i,scope in enumerate(queries):
            start=perf_counter_ns()
            proof=db.receipt('actor',scope) if rollup else db.total('actor',scope)
            samples.append(perf_counter_ns()-start)
            values.append(proof.value)
            if rollup and i%30==0:
                start=perf_counter_ns()
                audited=db.expand(proof)
                expand.append(perf_counter_ns()-start)
                assert len(audited.refs)==65 and audited.value==proof.value
        db.close()
        stats['rollup' if rollup else 'projected']=dict(
            n_events=len(events),n_queries=len(queries),sum_values=sum(values),
            ms_write=round(write/1e6,3),disk=path.stat().st_size,
            median_us=round(median(samples)/1e3,3),
            expansion_median_us=round(median(expand)/1e3,3) if expand else None)
    assert stats['rollup']['sum_values']==stats['projected']['sum_values']
    return stats

if __name__=='__main__':
    with TemporaryDirectory() as directory:
        root=Path(directory)
        print(json.dumps(dict(checked_receipts=verify(root),performance=bench(root)),indent=2))

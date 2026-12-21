"""Matched structured control and independent scan oracle for ProofMemory."""
import json
from collections import Counter
from pathlib import Path
import random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from proof_memory import ProofMemory

SEEDS=(14417,14431,14447,14459)

def oracle(events, key, tick, known):
    actor,scope=key
    slots={}
    for ref,(a,s,i,t,v) in enumerate(events,1):
        if (a,s)!=(actor,scope) or (known is not None and ref>known) or (
                tick is not None and t>tick):
            continue
        slots.setdefault(i,[]).append((t,ref,tuple(sorted(set(v))) if i=='' else v))
    def at(item):
        values=slots.get(item)
        if not values:
            return None,None,False
        current=max(x[0] for x in values)
        rows=[(ref,v) for t,ref,v in values if t==current]
        return rows[0][1],rows[0][0],len({v for _,v in rows})>1

    members,root,conflict=at('')
    if root is None:
        return None,'open_scope',()
    if conflict:
        return None,'conflicting_manifest',()
    refs=[root]
    value=0
    for item in members:
        tested,ref,conflict=at(item)
        if conflict:
            return None,'conflicting_operand',()
        if tested is None:
            return None,'missing_operand',()
        value+=tested
        refs.append(ref)
    return value,'resolved',tuple(refs)

def fixture(seed):
    rng=random.Random(seed)
    rows=[]
    probes=[]
    for i in range(18):
        actor=f'owner-{i%3}'
        scope=f'case-{i}'
        key=(actor,scope)
        actors=(actor,f'distractor-{i%2}')
        n=rng.randrange(2,11)
        items=[f'line-{j}' for j in range(n)]
        events=[(*key,'',1,items),(*key,'',7,items[:-1]),(*key,'',13,items)]
        for j,item in enumerate(items):
            amount=rng.randrange(100,9000)
            events += [(*key,item,2,amount),(*key,item,5,amount+27),
                       (*key,item,5,amount+27),(actors[1],scope,item,6,amount+73)]
            if j==n-1:
                events += [(*key,item,5,amount+32),(*key,item,12,None)]
        if i%3==0:
            events.append((*key,'',13,['undeclared-cost']))
        if i%3==1:
            events.append((*key,items[-1],15,45))
        rows.extend(events)
        probes.extend((key,t) for t in (0,3,5,7,12,13,16,None))
        probes.append(((actors[1],scope),None))
    rng.shuffle(rows)
    queries=[(key,t,w) for key,t in probes for w in (None,len(rows)//3,len(rows)*2//3)]
    return rows,queries

def verified(root):
    counts=Counter()
    for seed in SEEDS:
        rows,queries=fixture(seed)
        for projected in (False,True):
            path=root/f'checked-{seed}-{projected}'
            db=ProofMemory(path,project=projected)
            db.append(rows)
            try:
                db.append([('owner-0','bad','',1,['cost']),('owner-0','bad','cost',1,-1)])
            except ValueError:
                pass
            else:
                raise AssertionError('invalid batch must roll back')
            for reopened in (False,True):
                if reopened:
                    db.close()
                    db=ProofMemory(path,project=projected)
                assert db.total('owner-0','bad').reason=='open_scope'
                for key,tick,known in queries:
                    result=db.total(*key,effective=tick,known=known)
                    assert (result.value,result.reason,result.refs)==oracle(rows,key,tick,known)
                    if projected and reopened:
                        counts[result.reason]+=1
            db.close()
    return counts

def performance(root):
    rng=random.Random(14471)
    scopes=[f'order-{i}' for i in range(120)]
    rows=[]
    for scope in scopes:
        items=[f'charge-{i}' for i in range(9)]
        rows.append(('payer',scope,'',1,items))
        for i in range(99):
            rows.append(('payer',scope,items[i%len(items)],i+2,rng.randrange(100,2000)))
    rng.shuffle(rows)
    queries=[rng.choice(scopes) for _ in range(3000)]
    metrics={}
    for project in (False,True):
        path=root/f'payer-{project}'
        db=ProofMemory(path,project=project)
        begin=perf_counter_ns()
        db.append(rows)
        write=perf_counter_ns()-begin
        results=[]
        for scope in queries:
            begin=perf_counter_ns()
            result=db.total('payer',scope)
            results.append((perf_counter_ns()-begin,result.value))
        db.close()
        metrics['projected' if project else 'indexed']=dict(
            events=len(rows),queries=len(queries),ms_write=round(write/1e6,3),
            median_us=round(median([x[0] for x in results])/1e3,3),
            bytes=path.stat().st_size,
            checksum=sum(x[1] for x in results))
    assert metrics['projected']['checksum']==metrics['indexed']['checksum']
    return metrics

if __name__=='__main__':
    with TemporaryDirectory() as directory:
        root=Path(directory)
        print(json.dumps(dict(oracle=verified(root),performance=performance(root)),indent=2))

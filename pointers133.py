"""Four-pointer benchmark for actor, temporal and scope constraints."""
import argparse
import itertools
import json
import random
from collections import Counter
from math import log

from instruction130 import execute
from long120 import Dense, terms

SEEDS=(13311,13327,13361,13381)
LAYOUTS=('direct','actor','future','conflict','scope')
OPERATIONS=('status','days','delta')
OPWORDS={'status':'set status on off','days':'completed date','delta':'paid USD dollars'}
CAP=4

def fixture(seed):
    rng=random.Random(seed)
    for i in range(60):
        mode=LAYOUTS[i%len(LAYOUTS)]
        op=OPERATIONS[(i//len(LAYOUTS))%len(OPERATIONS)]
        actor,near=rng.sample(('Mira','Dara','Tara','Omar','Iris','Lev'),2)
        keys=rng.sample(('Drum','Flute','Gate','Shelf','Dial','Bell','Lamp','Radio'),2)
        if op=='status':
            keys=keys[:1]
        a,b=sorted(rng.sample(range(5,15),2))
        prefix='2023-06-'
        rows=[]
        old=[]
        gold=[]
        def make(name,key,value):
            if op=='status':return f'{name} set {key} to {value}'
            if op=='days':return f'{name} completed {key}'
            return f'{name} paid USD {value} for {key}'
        values=('on','off') if op=='status' else (None,None) if op=='days' else (90,35)
        truth='on' if op=='status' else str(b-a) if op=='days' else '55'
        for slot,key in enumerate(keys):
            stamp=(a,b)[slot]
            text=make(actor,key,values[slot])
            gold.append(text)
            rows.append((stamp,text))
            # Older state and close lexical collisions for both slots.
            past='off' if op=='status' else None if op=='days' else values[slot]-5
            older=make(actor,key,past)
            old.append(older)
            rows.append((stamp-2,older))
            for who in (near,'Nira','Mina'):
                rows.append((stamp+2,make(who,key,past)))
            rows.append((stamp+2,f'{actor} discussed whether {key} was ready'))
        if mode=='actor':
            for k in keys:rows.append((19,make(near,k,'on' if op=='status' else 99)))
        if mode=='future':
            for k in keys:rows.append((23,make(actor,k,'off' if op=='status' else 77)))
        if mode=='conflict':
            if op=='days':
                # A tie of duplicate completions carries no polarity conflict.
                # Instead the second key is missing under the as-of clock.
                rows=[(t,s) for t,s in rows if s not in (gold[1],old[1])]
            else:
                v='off' if op=='status' else 122
                rows.append((a,make(actor,keys[0],v)))
            truth=None
        if mode=='scope':
            # No completed operand. Negated and quoted statements overlap fully.
            j=len(keys)-1
            rows=[(t,s) for t,s in rows if s not in (gold[j],old[j])]
            rows.extend([(18,f'{near} said "{gold[j]}"'),
                         (19,f'It is false that {gold[j]}')])
            truth=None
        for j in range(3):
            rows.append((1+j,f'{near} reviewed the report and discussed routine plans'))
        rng.shuffle(rows)
        records=[(j,f'{prefix}{t:02d}',s) for j,(t,s) in enumerate(rows,1)]
        gold_pairs=set(zip((a,b),gold))
        truth_ids=[j for j,t,s in records if (int(t[-2:]),s) in gold_pairs] if truth is not None else []
        yield dict(actor=actor,keys=keys,operation=op,asof=prefix+'20',answer=truth,
                   truth_ids=truth_ids,records=records,layout=mode)

def bm25(query,texts):
    bags=list(map(lambda s:Counter(terms(s)),texts))
    avg=sum(sum(b.values()) for b in bags)/max(1,len(bags))
    q=sorted(set(terms(query)))
    idf={term:log((len(bags)+1)/(sum(term in b for b in bags)+.5)) for term in q}
    return [sum(idf[t]*2.2*b[t]/(b[t]+1.2*(.25+.75*sum(b.values())/max(1,avg)))
                for t in q if t in b) for b in bags]

def outputs(case,dense):
    visible=[r for r in case['records'] if r[1]<=case['asof']]
    docs=[s for _,_,s in visible]
    queries=[f"{case['actor']} {key} {OPWORDS[case['operation']]}" for key in case['keys']]
    emb=dense.embed(queries+docs)
    scores=emb[:len(queries)]@emb[len(queries):].T
    out={}
    for method in ('bm25','dense'):
        slots=[]
        for i,query in enumerate(queries):
            value=bm25(query,docs) if method=='bm25' else scores[i]
            order=sorted(range(len(docs)),key=lambda j:(float(value[j]),visible[j][1],visible[j][0]),
                         reverse=True)
            slots.append([visible[j][0] for j in order[:CAP//len(queries)]])
        out[method]=slots
    return out

def solve(case,available):
    values=set()
    for picks in itertools.permutations(available,len(case['keys'])):
        val=execute(case,dict(operation=case['operation'],refs=list(picks)))
        if val is not None:
            values.add(val)
    return next(iter(values)) if len(values)==1 else None

def evaluate(case,slots,full=False):
    picked=set(itertools.chain.from_iterable(slots))
    assert len(picked)<=CAP
    truth=case['answer']
    ta=set(case['truth_ids'])
    visible=[r for r in case['records'] if r[1]<=case['asof']]
    answer=solve(case if full else dict(case,records=[r for r in visible if r[0] in picked]),
                 sorted(picked))
    return dict(n=1,answerable=truth is not None,available=bool(ta and ta<=picked),
        top=bool(ta and ta=={s[0] for s in slots}),exact=answer==truth,
        correct_answer=truth is not None and answer==truth,
        unsupported=truth is None and answer is not None,
        wrong_definite=truth is not None and answer is not None and answer!=truth,
        abstained=answer is None)

def run(model):
    dense=Dense(model)
    scored={}
    for seed in SEEDS:
        for case in fixture(seed):
            assert solve(case,[r[0] for r in case["records"]]) == case["answer"]
            chosen=outputs(case,dense)
            for method,slots in chosen.items():
                for condition in (False,True):
                    key=method+('_full_validator' if condition else '_bounded')
                    scored.setdefault(key,{}).setdefault(case['layout'],Counter()).update(
                        evaluate(case,slots,condition))
    return scored

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('model')
    a=p.parse_args()
    print(json.dumps(run(a.model),indent=2))

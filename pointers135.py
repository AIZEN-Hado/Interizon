"""Fresh LongMemEval marked-turn evaluation under four passage slots."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from math import log
from pathlib import Path
from time import perf_counter

from dates124 import sorted_cases
from long120 import CAP, Dense, date, terms

PREVIOUS = ('long120','reader121','ceiling122','graph123','dates124',
            'relative125','operand126','numeric127','numeric128','scope129','grounding131')
GROUPS = ('knowledge-update','multi-session')
TARGET = 12

def seen():
    def visit(obj):
        if isinstance(obj, dict):
            if 'id' in obj and isinstance(obj['id'],str):
                yield obj['id']
            for value in obj.values():
                yield from visit(value)
        elif isinstance(obj, list):
            for value in obj:
                yield from visit(value)
    return set().union(*(set(visit(json.loads(Path(__file__).with_name(f'{n}.json').read_text())))
                         for n in PREVIOUS))

def sample(data):
    excluded=seen()
    taken=Counter()
    for case in sorted_cases(data,184,500):
        ident,group=case['question_id'],case['question_type']
        if (ident in excluded or group not in GROUPS or taken[group]>=TARGET
                or ident.endswith('_abs') or not case['answer_session_ids']):
            continue
        taken[group]+=1
        yield case
    assert taken == dict.fromkeys(GROUPS,TARGET), taken

@dataclass(frozen=True)
class Window:
    session: str
    stamp: object
    ordinal: int
    turn: int
    text: str

def windows(case):
    cutoff=date(case['question_date'])
    for sid,stamp,session in zip(case['haystack_session_ids'],case['haystack_dates'],
                                 case['haystack_sessions'],strict=True):
        stamp=date(stamp)
        if stamp>cutoff:
            continue
        for tid,turn in enumerate(session):
            words=turn['content'].split()
            for offset in range(0,len(words),56):
                yield Window(sid,stamp,offset,tid,turn['role']+': '+' '.join(words[offset:offset+80]))
                if offset+80>=len(words):
                    break

def lexical(question, pool):
    query=sorted(set(terms(question)))
    counts=[Counter(terms(w.text)) for w in pool]
    average=sum(map(lambda c:sum(c.values()),counts))/len(pool)
    idf={term:log((len(pool)+1)/(sum(term in c for c in counts)+.5)) for term in query}
    values=[]
    for c in counts:
        norm=1.2*(.25+.75*sum(c.values())/average)
        values.append(sum(idf[q]*2.2*c[q]/(c[q]+norm) for q in query if q in c))
    return values

def rank(question,pool,dense,depths=(1,2)):
    lex=lexical(question,pool)
    grouped=defaultdict(list)
    for i,row in enumerate(pool):
        grouped[row.session].append(i)
    short=[sorted(indices,key=lambda i:(-lex[i],i))[:2] for indices in grouped.values()]
    starts=perf_counter()
    subset=[i for indices in short for i in indices[:max(depths)]]
    emb=dense.embed([question]+[pool[i].text for i in subset])
    latent=dict(zip(subset,emb[1:]@emb[0],strict=True))
    dense_ms=1000*(perf_counter()-starts)
    ceiling=max(lex)
    oldest=min(row.stamp for row in pool)
    span=max(1.,(max(row.stamp for row in pool)-oldest).total_seconds())
    first=[indices[0] for indices in short]

    def order(indices,values):
        return sorted(indices,key=lambda i:(values[i],pool[i].stamp,i),reverse=True)

    def take(indices):
        result={}
        for i in indices:
            row=pool[i]
            result.setdefault(row.session,row)
            if len(result)==CAP:
                break
        return list(result.values())

    results={}
    for depth in depths:
        indices=first if depth==1 else subset
        temporal={i:lex[i]+.15*ceiling*(pool[i].stamp-oldest).total_seconds()/span for i in indices}
        t=order(indices,temporal)
        d=order(indices,latent)
        a={i:1/(12+j) for j,i in enumerate(t)}
        b={i:1/(12+j) for j,i in enumerate(d)}
        f=order(indices,{i:a[i]+b[i] for i in indices})
        results.update({f'temporal{depth}':take(t),f'dense{depth}':take(d),f'rrf{depth}':take(f)})
    return results,[len(first),len(subset)],dense_ms

def grade(case,methods,pool):
    gold=set(case['answer_session_ids'])
    marks={(sid,i) for sid,turns in zip(case['haystack_session_ids'],case['haystack_sessions'],strict=True)
           if sid in gold for i,t in enumerate(turns) if t.get('has_answer')}
    marked_sessions={row.session for row in pool if (row.session,row.turn) in marks}
    scored={}
    for method,rows in methods.items():
        assert len(rows)<=CAP and len({r.session for r in rows})==len(rows)
        sessions={r.session for r in rows}
        marked={r.session for r in rows if (r.session,r.turn) in marks}
        scored[method]=dict(hit_session=bool(gold&sessions),full_session=gold<=sessions,
                            hit_marked=bool(marked),full_marked=gold<=marked)
    return gold<=marked_sessions,scored

def run(path,model):
    corpus=json.loads(Path(path).read_text())
    assert len(corpus)==500 and len({c['question_id'] for c in corpus})==500
    dense=Dense(model)
    result=[]
    times=[]
    for case in sample(corpus):
        pool=list(windows(case))
        found,candidates,dense_ms=rank(case['question'],pool,dense)
        ceiling,scores=grade(case,found,pool)
        result.append(dict(id=case['question_id'],group=case['question_type'],
                           candidates=candidates,oracle_marked=ceiling,scores=scores))
        times.append(dense_ms)
    return dict(rows=result,mean_shared_dense_ms=round(sum(times)/len(times),3))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('path')
    p.add_argument('model')
    a=p.parse_args()
    print(json.dumps(run(a.path,a.model),indent=2))

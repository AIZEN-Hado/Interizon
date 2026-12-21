"""Fix the session shortlist and test within-session evidence reranking."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from time import perf_counter

from dates124 import sorted_cases
from long120 import CAP, Dense
from pointers135 import GROUPS, TARGET, grade, lexical, rank, seen, windows

ROOT = Path(__file__).resolve().parent

def sample(data):
    excluded=seen()|{r['id'] for r in json.loads((ROOT/'pointers135.json').read_text())['rows']}
    taken=Counter()
    for c in sorted_cases(data,184,500):
        ident, group=c['question_id'],c['question_type']
        if (group in GROUPS and taken[group]<TARGET and ident not in excluded
                and not ident.endswith('_abs') and c['answer_session_ids']):
            taken[group]+=1
            yield c
    assert taken==dict.fromkeys(GROUPS,TARGET),taken

def order(indices, values):
    return sorted(indices,key=lambda i:(-values[i],i))

def run_case(case,model):
    question=case['question']
    pool=list(windows(case))
    fixed,_,_=rank(question,pool,model,depths=(1,))
    lexical_reference=fixed['rrf1']
    by_session=defaultdict(list)
    for row in pool:
        by_session[row.session].append(row)
    shortlisted={r.session for r in lexical_reference}
    candidate_pool=[r for r in pool if r.session in shortlisted]
    if not candidate_pool:
        raise ValueError('No visible shortlist for '+case['question_id'])
    begin=perf_counter()
    lexical_scores=lexical(question,pool)
    global_lex=dict(zip(pool,lexical_scores,strict=True))
    emb=model.embed([question]+[r.text for r in candidate_pool])
    dense_scores=dict(zip(candidate_pool,emb[1:]@emb[0],strict=True))
    methods={k:[] for k in ('lexical','dense','local_rrf','neighbor_rrf')}
    for sid in (r.session for r in lexical_reference):
        inputs=by_session[sid]
        l=[global_lex[r] for r in inputs]
        d=[dense_scores[r] for r in inputs]
        r=range(len(inputs))
        left,right=order(r,l),order(r,d)
        a={i:1/(12+j) for j,i in enumerate(left)}
        b={i:1/(12+j) for j,i in enumerate(right)}
        score={i:a[i]+b[i] for i in r}
        anchor=inputs[left[0]]
        neighbors=[i for i in r if abs(inputs[i].turn-anchor.turn)<=1]
        for method,i in [('lexical',left[0]),('dense',right[0]),
                         ('local_rrf',order(r,score)[0]),
                         ('neighbor_rrf',order(neighbors,score)[0])]:
            methods[method].append(inputs[i])
    delta_ms=1000*(perf_counter()-begin)
    assert methods['lexical']==lexical_reference
    for selected in methods.values():
        assert {r.session for r in selected}==shortlisted and len(selected)<=CAP
        assert sum(len(r.text.split())-1 for r in selected)<=CAP*80
    oracle,points=grade(case,methods,pool)
    fixed_ceiling,_=grade(case,{},candidate_pool)
    row=dict(id=case['question_id'],group=case['question_type'],
             oracle=oracle,fixed_ceiling=fixed_ceiling,
             candidates=len(candidate_pool),scores=points)
    return row,delta_ms

def run(path,dir):
    data=json.loads(Path(path).read_text())
    assert len(data)==500
    model=Dense(dir)
    rows=[]
    time=[]
    for case in sample(data):
        row,ms=run_case(case,model)
        rows.append(row)
        time.append(ms)
    return dict(rows=rows,mean_shared_rerank_ms=round(sum(time)/len(time),3))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('path')
    p.add_argument('model')
    a=p.parse_args()
    print(json.dumps(run(a.path,a.model),indent=2))

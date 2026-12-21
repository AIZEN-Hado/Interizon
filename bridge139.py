"""Neighbor-context passage selection with a shared answer reader."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from time import perf_counter

from dates124 import sorted_cases
from long120 import CAP, Dense
from pointers135 import lexical, rank, seen, windows
from reader121 import Extractive, outcome, words

ROOT=Path(__file__).resolve().parent
N_ABSTAIN=8
N_UPDATE=3
NEIGHBOR_WEIGHT=.35

def fresh_cases(data):
    excluded=seen()
    for name in ('pointers135','pointers137','anchors138'):
        excluded.update(row['id'] for row in json.loads((ROOT/f'{name}.json').read_text())['rows'])
    counts=Counter()
    for case in sorted_cases(data,184,500):
        ident,kind=case['question_id'],case['question_type']
        if ident in excluded:
            continue
        if ident.endswith('_abs'):
            kind='abstention'
        elif not case['answer_session_ids']:
            continue
        target={'knowledge-update':N_UPDATE,'multi-session':10,'abstention':N_ABSTAIN}.get(kind,0)
        if counts[kind]<target:
            counts[kind]+=1
            yield case,kind
    assert {k:v for k,v in counts.items() if v}=={
        'knowledge-update':N_UPDATE,'multi-session':10,'abstention':N_ABSTAIN},counts

def marked_in(case):
    gold=set(case['answer_session_ids'])
    return {(sid,i) for sid,turns in zip(case['haystack_session_ids'],case['haystack_sessions'],strict=True)
            if sid in gold for i,t in enumerate(turns) if t.get('has_answer')}

def shortlist(case,dense):
    pool=list(windows(case))
    selected,_,_=rank(case['question'],pool,dense,depths=(1,))
    begin=perf_counter()
    bm=dict(zip(pool,lexical(case['question'],pool),strict=True))
    reference=selected['rrf1']
    by_session=defaultdict(list)
    for row in pool:
        by_session[row.session].append(row)
    propagated=[]
    for winner in reference:
        rows=by_session[winner.session]
        turn_max=defaultdict(float)
        for row in rows:
            turn_max[row.turn]=max(turn_max[row.turn],bm[row])
        propagated.append(max(rows,key=lambda row:
            bm[row]+NEIGHBOR_WEIGHT*max(turn_max.get(row.turn-1,0),turn_max.get(row.turn+1,0))))
    extra=1000*(perf_counter()-begin)
    return dict(temporal_bm25=selected['temporal1'],dense_session=selected['dense1'],
                lexical=reference,neighbor=propagated),pool,bm,extra

def run_case(case,kind,dense,reader,threshold):
    start=perf_counter()
    arms,pool,bm,extra=shortlist(case,dense)
    rank_ms=1000*(perf_counter()-start)
    gold=set(case['answer_session_ids'])
    marked=marked_in(case)
    diagnostic={}
    for row in pool:
        if (row.session,row.turn) in marked and (
                row.session not in diagnostic or bm[row]>bm[diagnostic[row.session]]):
            diagnostic[row.session]=row
    if kind!='abstention':
        arms['marked_oracle']=sorted(diagnostic.values(),key=bm.__getitem__,reverse=True)[:CAP]
    scored={}
    for name,rows in arms.items():
        assert len(rows)<=CAP and len({r.session for r in rows})==len(rows)
        assert sum(len(r.text.split())-1 for r in rows)<=CAP*80
        predicted,marg=reader.propose(case['question'],[(r.session,r.text) for r in rows])
        stats=outcome(predicted,marg,threshold,case['answer'],kind=='abstention')
        result=dict(stats,full_session=bool(gold) and gold<={r.session for r in rows},
                    full_marked=bool(gold) and gold<={r.session for r in rows
                                                     if (r.session,r.turn) in marked},
                    literal_gold=bool(words(case['answer'])) and any(
                        ' '+' '.join(words(case['answer']))+' ' in ' '+' '.join(words(r.text))+' '
                        for r in rows))
        scored[name]=result
    return dict(id=case['question_id'],group=kind,scores=scored),[rank_ms,extra]

def run(path,retriever,reader):
    data=json.loads(Path(path).read_text())
    assert len(data)==500 and len({c['question_id'] for c in data})==500
    cases=list(fresh_cases(data))
    model=Dense(retriever)
    extract=Extractive(reader)
    threshold=json.loads((ROOT/'reader121.json').read_text())['threshold']
    all_rows=[run_case(case,kind,model,extract,threshold) for case,kind in cases]
    return dict(threshold=threshold,rows=[row for row,_ in all_rows],
                mean_ms=[round(sum(ms[i] for _,ms in all_rows)/len(all_rows),3) for i in range(2)])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('corpus')
    p.add_argument('dense')
    p.add_argument('reader')
    a=p.parse_args()
    print(json.dumps(run(a.corpus,a.dense,a.reader),indent=2))

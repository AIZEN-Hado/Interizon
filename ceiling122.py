"""Diagnostic only: give the extractive reader gold-marked turns."""
import json,sys
from collections import Counter
from pathlib import Path

from long120 import CAP,date,partition,terms
from reader121 import Extractive,outcome,words


def pick(case):
    query=set(terms(case['question']))
    cutoff=date(case['question_date'])
    gold=set(case['answer_session_ids'])
    chosen=[]
    for ts,sid,session in zip(case['haystack_dates'],case['haystack_session_ids'],
                              case['haystack_sessions'],strict=True):
        if sid not in gold or date(ts)>cutoff:
            continue
        candidates=[]
        for turn in session:
            if not turn.get('has_answer'):
                continue
            source=turn['content'].split()
            for j in range(0,len(source),56):
                window=turn['role']+': '+' '.join(source[j:j+80])
                candidates.append((len(query&set(terms(window))),window))
                if j+80>=len(source):
                    break
        if candidates:
            score,context=max(candidates,key=lambda x:x[0])
            chosen.append((score,sid,context))
    chosen.sort(key=lambda x:-x[0])
    return [(sid,context) for _,sid,context in chosen[:CAP]]

def run(path,weights,baseline_file):
    corpus=json.loads(Path(path).read_text())
    baseline=json.loads(Path(baseline_file).read_text())
    reader=Extractive(weights)
    rows=[]
    for case in partition(corpus)['test']:
        if case['question_id'].endswith('_abs'):
            continue
        groups=pick(case)
        predicted,score=reader.propose(case['question'],groups)
        answer=case['answer']
        result=outcome(predicted,score,baseline['threshold'],answer,False)
        g=' '.join(words(answer))
        extractable=bool(g) and any(f' {g} ' in ' '+' '.join(words(txt))+' ' for _,txt in groups)
        rows.append(dict(id=case['question_id'],group=case['question_type'],selected=len(groups),
                         literal_contained=extractable,metrics=result))
    checked={r['id']:r['metrics'] for r in baseline['rows']}
    out={}
    for kind in sorted({r['group'] for r in rows}|{'overall'}):
        group=[r for r in rows if kind=='overall' or kind==r['group']]
        out[kind]={'n':len(group),'any_marked':sum(r['selected']>0 for r in group),
                  'literal_contained':sum(r['literal_contained'] for r in group),
                  'oracle_exact':sum(r['metrics']['exact'] for r in group),
                  'oracle_f1':round(sum(r['metrics']['f1'] for r in group)/len(group),6),
                  'dense_exact':sum(checked[r['id']]['dense']['exact'] for r in group)}
    return dict(metrics=out,rows=rows)

if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:]),indent=2))

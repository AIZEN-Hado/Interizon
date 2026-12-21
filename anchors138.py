"""Question-anchor and role ablation on a fixed LongMemEval shortlist."""
import argparse
from collections import Counter, defaultdict
import json
from math import log
from pathlib import Path
import re
from time import perf_counter

from dates124 import sorted_cases
from long120 import CAP, Dense
from pointers135 import GROUPS, TARGET, grade, lexical, rank, seen, windows
from pointers137 import order

ROOT = Path(__file__).resolve().parent
STOP = set("""a an and are as at be been by can could did do does for from had
has have how i in is it me my of on or our s so than that the their them there
these they this those to up was were what when where which who why will with
would you your latest current currently last most recent previously""".split())
TOKEN = re.compile(r"[a-z]+|[0-9]+")

def normalized(text):
    return {token[:-1] if len(token)>4 and token.endswith('s') and
            not token.endswith(('ss','us','is')) else token
            for token in TOKEN.findall(text.lower())}

def select_cases(data, prior=(135,137), count=TARGET):
    excluded = seen()
    for number in prior:
        excluded.update(row['id'] for row in
                        json.loads((ROOT/f'pointers{number}.json').read_text())['rows'])
    taken = Counter()
    for case in sorted_cases(data,184,500):
        ident,group = case['question_id'],case['question_type']
        if (group in GROUPS and taken[group]<count and ident not in excluded
                and not ident.endswith('_abs') and case['answer_session_ids']):
            taken[group] += 1
            yield case
    assert taken == dict.fromkeys(GROUPS,count), taken

def anchors(question, words_by_window):
    counts = Counter(word for words in words_by_window for word in words)
    available = (normalized(question)-STOP)&counts.keys()
    weights = {word:log((len(words_by_window)+1)/(counts[word]+.5))
               for word in available}
    return sorted(weights.items(),key=lambda pair:(-pair[1],pair[0]))[:6]

def coverage(weights,words):
    return sum(w for token,w in weights if token in words)/max(
        1e-9,sum(w for _,w in weights))

def candidate_set(case, model):
    question = case['question']
    pool = list(windows(case))
    fixed,_,_ = rank(question,pool,model,depths=(1,))
    reference = fixed['rrf1']
    shortlisted = {row.session for row in reference}
    selected = [row for row in pool if row.session in shortlisted]
    assert selected and len(reference)<=CAP
    by_session = defaultdict(list)
    for row in selected:
        by_session[row.session].append(row)
    return pool, reference, selected, by_session

def methods(case,model):
    pool, reference, selected, by_session = candidate_set(case,model)
    question = case['question']
    began = perf_counter()
    lexical_scores = dict(zip(pool,lexical(question,pool),strict=True))
    word_sets = {row:normalized(row.text.split(': ',1)[1]) for row in pool}
    weights = anchors(question,[word_sets[row] for row in pool])
    role_enabled = case['question_type']=='knowledge-update'
    chosen = {name:[] for name in ('lexical','dense','role','anchors','anchors_role')}
    for control in reference:
        rows = by_session[control.session]
        base = [lexical_scores[row] for row in rows]
        scale = max(max(base),1e-9)
        score = [b/scale for b in base]
        additions = [.25*coverage(weights,word_sets[row]) for row in rows]
        roles = [.15*(role_enabled and row.text.startswith('user: ')) for row in rows]
        for name,values in [
                ('lexical',base),
                ('role',[s+r for s,r in zip(score,roles)]),
                ('anchors',[s+a for s,a in zip(score,additions)]),
                ('anchors_role',[s+a+r for s,a,r in zip(score,additions,roles)])]:
            chosen[name].append(rows[order(range(len(rows)),values)[0]])
    lexical_ms = 1000*(perf_counter()-began)
    began = perf_counter()
    vectors = model.embed([question]+[row.text for row in selected])
    dense_scores = dict(zip(selected,vectors[1:]@vectors[0],strict=True))
    for control in reference:
        rows = by_session[control.session]
        chosen['dense'].append(max(rows,key=dense_scores.__getitem__))
    assert chosen['lexical']==reference
    for rows in chosen.values():
        assert {r.session for r in rows}=={r.session for r in reference}
        assert len(rows)==len(reference)
        assert sum(len(r.text.split())-1 for r in rows)<=80*CAP
    return chosen,pool,selected,[lexical_ms,1000*(perf_counter()-began)]

def run_case(case, model):
    chosen,pool,selected,ms = methods(case,model)
    oracle,points = grade(case,chosen,pool)
    fixed,_ = grade(case,{},selected)
    refs = {method:[[r.session,r.turn,r.ordinal] for r in rows]
            for method,rows in chosen.items()}
    return dict(id=case['question_id'],group=case['question_type'],
                oracle=oracle,fixed_ceiling=fixed,candidates=len(selected),
                scores=points,refs=refs),ms

def run(path, model):
    data = json.loads(Path(path).read_text())
    assert len(data)==500 and len({c['question_id'] for c in data})==500
    dense = Dense(model)
    results = [run_case(case,dense) for case in select_cases(data)]
    return dict(rows=[row for row,_ in results],
                mean_ms=[round(sum(ms[i] for _,ms in results)/len(results),3) for i in range(2)])

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('path')
    parser.add_argument('model')
    args = parser.parse_args()
    print(json.dumps(run(args.path,args.model),indent=2))

"""Fresh-frozen test of lexical and dense-supported bridge reranking."""
import hashlib,json,sys
from collections import Counter
from pathlib import Path
import numpy as np
from long120 import CAP, Dense, candidates, terms

STOP=set("a an the and or this that then with for from on in to is it at what how i my your you our we of my as if are was can have be".split())
SALT="branch120:"

def rankcase(case,dense):
    pool=candidates(case)
    if not pool:
        return {m:[] for m in ('temporal','dense','rrf','lex_graph','fusion_graph')}
    emb=dense.embed([case["question"]]+[r[3] for r in pool])
    latent=emb[1:] @ emb[0]
    earliest=min(r[1] for r in pool)
    span=max(1,(max(r[1] for r in pool)-earliest).total_seconds())
    ceiling=max(r[4] for r in pool)
    time=[r[4]+.15*ceiling*(r[1]-earliest).total_seconds()/span for r in pool]
    def sort(values):
        return sorted(range(len(pool)),key=lambda i:(values[i],pool[i][1],pool[i][2]),reverse=True)
    tr=sort(time)
    nr=sort(latent)
    reciprocal=lambda order:{index:1/(12+rank) for rank,index in enumerate(order)}
    a,b=reciprocal(tr),reciprocal(nr)
    fusion=[a[i]+b[i] for i in range(len(pool))]
    fr=sort(fusion)
    docs=[set(terms(r[3]))-STOP-set(terms(case["question"])) for r in pool]
    df=Counter(t for d in docs for t in d)
    salient=[{t for t in d if 2<=df[t]<=max(2,len(pool)//4) and len(t)>3} for d in docs]
    def bridge(initial,weights):
        picked=[initial[0]]
        while len(picked)<min(CAP,len(pool)):
            def score(i):
                affinity=max((sum(1/df[t] for t in salient[i]&salient[j]) for j in picked),default=0.)
                duplicate=max((len(docs[i]&docs[j])/max(1,len(docs[i]|docs[j])) for j in picked),default=0.)
                return weights[i]/weights[initial[0]] + .15*min(1.,affinity) - .2*duplicate,tie[i]
            picked.append(max((i for i in initial if i not in picked),key=score))
        return picked
    tie={i:-i for i in range(len(pool))}
    return {m:[pool[i][0] for i in found[:CAP]] for m,found in
           [('temporal',tr),('dense',nr),('rrf',fr),('lex_graph',bridge(tr,a)),
            ('fusion_graph',bridge(fr,fusion))]}

def run(path,weights):
    data=json.loads(Path(path).read_text())
    rows=sorted(data,key=lambda r:hashlib.sha256((SALT+r['question_id']).encode()).digest())[120:184]
    dense=Dense(weights)
    details=[]
    for case in rows:
        group='abstention' if case['question_id'].endswith('_abs') else case['question_type']
        methods=rankcase(case,dense)
        gold=set(case['answer_session_ids'])
        details.append(dict(id=case['question_id'],category=group,n_gold=len(gold),
                            hits={k:len(gold&set(v)) for k,v in methods.items()}))
    out={}
    for group in sorted({r['category'] for r in details}|{'overall'}):
        part=[r for r in details if r['category']!='abstention' and r['n_gold'] and
              (group=='overall' or group==r['category'])]
        if not part:
            continue
        out[group]={m:dict(n=len(part),full=sum(r['n_gold']==r['hits'][m] for r in part),
                           recall=round(float(np.mean([r['hits'][m]/r['n_gold'] for r in part])),6))
                    for m in part[0]['hits']}
    return dict(metrics=out,rows=details)
if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:]),indent=2))

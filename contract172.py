"""Scope-cue evidence ranking on independently annotated natural clauses."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from finqa158 import CAP,Doc,lexical
from long120 import Dense

SEED=17231
N=20
HYPOTHESES=('nda-7','nda-20')
STRATA=('Entailment','Contradiction','NotMentioned')
CUE=re.compile(r'\b(?:unless|except(?:ing|ions?)?|provided (?:that|however)|'
               r'notwithstanding|subject to|nothing in|however|to the extent)\b',re.I)

def load(path):
    with ZipFile(path) as folder:
        return json.loads(folder.read('contract-nli/test.json'))

def choice(doc,h):
    return doc['annotation_sets'][0]['annotations'][h]

def sample(data,exclude=(),seed=SEED,n=N):
    seen=set(exclude)
    counts=Counter()
    order=sorted(((doc,h) for doc in data['documents'] for h in HYPOTHESES),
                key=lambda e:sha256(f'{seed}:{e[0]["id"]}:{e[1]}'.encode()).digest())
    for doc,h in order:
        tag=choice(doc,h)['choice']
        if doc['id'] in seen or counts[tag]>=n:
            continue
        seen.add(doc['id'])
        counts[tag]+=1
        yield doc,h
    assert counts==dict.fromkeys(STRATA,n),counts

def windows(doc):
    for i,(left,right) in enumerate(doc['spans']):
        words=doc['text'][left:right].split()
        for j in range(0,len(words),56):
            yield Doc(f'{i}:{j}',' '.join(words[j:j+80]))
            if j+80>=len(words):
                break

def rankings(query,docs,dense):
    bm=lexical(query,docs)
    emb=dense.embed([query]+[d.text for d in docs])
    scores=emb[1:]@emb[0]
    index=range(len(docs))
    left=sorted(index,key=lambda i:(-bm[i],i))
    right=sorted(index,key=lambda i:(-scores[i],i))
    lrank={i:1/(12+j) for j,i in enumerate(left)}
    rrank={i:1/(12+j) for j,i in enumerate(right)}
    fused=sorted(index,key=lambda i:(-(lrank[i]+rrank[i]),i))
    hi,lo=float(max(scores)),float(min(scores))
    cue=[(float(v)-lo)/max(1e-9,hi-lo)+.12*bool(CUE.search(d.text))
         for d,v in zip(docs,scores,strict=True)]
    exception=sorted(index,key=lambda i:(-cue[i],i))
    return {name:[docs[i] for i in ordering[:CAP]] for name,ordering in
            [('bm25',left),('dense',right),('fusion',fused),('scope_cue',exception)]}

def evidence(doc,annotation,methods):
    expected={int(i) for i in annotation['spans']}
    results={}
    for name,rows in methods.items():
        assert len(rows)<=CAP and sum(len(r.text.split()) for r in rows)<=CAP*80
        picked={int(r.ident.split(':')[0]) for r in rows}
        complete_span={i for i in picked if len(doc['text'][slice(*doc['spans'][i])].split())<=80}
        hits=complete_span&expected
        results[name]=dict(any_source=bool(hits),complete=bool(expected) and expected<=complete_span,
                           correct_span_count=len(hits),windows=[r.ident for r in rows],
                           cue_count=sum(bool(CUE.search(r.text)) for r in rows))
    return results

def run(data,dense):
    rows=[]
    for doc,h in sample(data):
        annotation=choice(doc,h)
        chosen=rankings(data['labels'][h]['hypothesis'],list(windows(doc)),dense)
        rows.append(dict(id=doc['id'],hypothesis=h,label=annotation['choice'],
                         gold_spans=len(annotation['spans']),methods=evidence(doc,annotation,chosen)))
    return rows

if __name__=='__main__':
    print(json.dumps(run(load(sys.argv[1]),Dense(sys.argv[2])),indent=2))

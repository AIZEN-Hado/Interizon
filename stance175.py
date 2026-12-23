"""Separate relevance and clause stance for held-out hypothesis families."""
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier

from contract172 import CUE, Dense, HYPOTHESES, choice, evidence, rankings, windows
from contract173 import partition
from contract174 import measure
from finqa158 import lexical
from long120 import terms

SEED=17543
N=30
TGT=('nda-5','nda-16')
UNKNOWN='NotMentioned'
SUPPORT='Entailment'
OPPOSE='Contradiction'
NEG=re.compile(r"\b(?:no|not|never|prohibited|forbid\w*|neither|cannot)\b",re.I)
STOP=set('the some a an to or of may shall shallnot party parties information agreement in for and any'.split())

def features(query,text):
    q=set(terms(query))-STOP
    d=set(terms(text))-STOP
    shared=q&d
    row={f'd={w}':1 for w in d}
    row.update({f'q+d={w}':1 for w in shared})
    row.update(overlap=len(shared)/max(1,len(q)),neg=int(bool(NEG.search(text))),
               cue=int(bool(CUE.search(text))),
               aligned_neg=int(bool(NEG.search(query))==bool(NEG.search(text))))
    return row

class Model:
    def __init__(self,x,y):
        self.vec=DictVectorizer(sort=True)
        self.model=OneVsRestClassifier(LogisticRegression(
            solver='liblinear',class_weight='balanced',random_state=SEED))
        self.model.fit(self.vec.fit_transform(x),y)

    def probabilities(self,feats):
        scores=self.model.predict_proba(self.vec.transform(feats))
        return list(dict(zip(self.model.classes_,row,strict=True)) for row in scores)

def select(q,rows):
    scores=lexical(q,rows)
    return [rows[i] for i in sorted(range(len(rows)),key=lambda i:(-scores[i],i))]

def train(corpus):
    xrel,yrel,xstance,ystance,xdoc,ydoc=[],[],[],[],[],[]
    for tag in HYPOTHESES:
        q=corpus['labels'][tag]['hypothesis']
        for doc in corpus['documents']:
            annotation=choice(doc,tag)
            relevant=set(annotation['spans'])
            rows=select(q,list(windows(doc)))
            xdoc.append(features(q,' '.join(row.text for row in rows[:4])))
            ydoc.append(annotation['choice'])
            negatives=0
            for row in rows:
                span=int(row.ident.split(':')[0])
                if span in relevant:
                    if len(doc['text'][slice(*doc['spans'][span])].split())>80:
                        continue
                    item=features(q,row.text)
                    xrel.append(item)
                    yrel.append('relevant')
                    xstance.append(item)
                    ystance.append(annotation['choice'])
                elif negatives<4:
                    xrel.append(features(q,row.text))
                    yrel.append('irrelevant')
                    negatives+=1
    return Model(xrel,yrel),Model(xstance,ystance),Model(xdoc,ydoc)

def read(query,docs,models):
    relevance,stance,document=models
    fs=[features(query,r.text) for r in docs]
    if not fs:
        return dict.fromkeys(('document','clause','joint'),(UNKNOWN,0.0))
    r=relevance.probabilities(fs)
    s=stance.probabilities(fs)
    d=document.probabilities([features(query,' '.join(row.text for row in docs))])[0]
    modes={'document':d,
           'clause':{label:max(p.get(label,0.) for p in s) for label in (SUPPORT,OPPOSE)},
           'joint':{label:max(a['relevant']*p.get(label,0.) for a,p in zip(r,s))
                    for label in (SUPPORT,OPPOSE)}}
    result={}
    for mode,scores in modes.items():
        ordered=sorted(scores,key=lambda x:(-scores[x],x))
        first,second=ordered[:2]
        result[mode]=first,float(scores[first]-scores[second])
    return result

def calibrate(dev,models):
    options=(0.,.05,.1,.15,.2,.3,.45,.6,.8,1.01)
    predictions=[]
    for tag in HYPOTHESES:
        q=dev['labels'][tag]['hypothesis']
        for doc in dev['documents']:
            chosen=select(q,list(windows(doc)))[:4]
            ann=choice(doc,tag)
            hit=evidence(doc,ann,{'chosen':chosen})['chosen']['any_source']
            predictions.append((ann['choice'],hit,read(q,chosen,models)))
    thresholds={}
    for mode in ('document','clause','joint'):
        def quality(cut):
            total=good=bad=unknown=0
            for y,hit,pred in predictions:
                name,margin=pred[mode]
                guess=name if margin>=cut else UNKNOWN
                good+=guess==y and guess!=UNKNOWN and hit
                bad+=guess!=UNKNOWN and guess!=y
                unknown+=y==UNKNOWN and guess!=UNKNOWN
                total+=y==UNKNOWN
            return (unknown<=.2*total,good-2*bad,-bad,cut)
        thresholds[mode]=max(options,key=quality)
    return thresholds

def run(path,dense):
    original=partition(path,'train')
    official_dev=partition(path,'dev')
    test=partition(path,'test')
    models=train(original)
    bounds=calibrate(official_dev,models)
    old_docs={r['id'] for n in (172,173) for r in json.loads(
         Path(__file__).with_name(f'contract{n}.json').read_text())}
    old_docs.update(r['id'] for r in json.loads(Path(__file__).with_name('contract174.json').read_text())['rows'])
    ordered=sorted(test['documents'],key=lambda d:sha256(f'{SEED}:{d["id"]}'.encode()).digest())[:N]
    results=[]
    for doc in ordered:
        pool=list(windows(doc))
        for tag in TGT:
            q=test['labels'][tag]['hypothesis']
            annotation=choice(doc,tag)
            variants=rankings(q,pool,dense)
            top={m:variants[m] for m in ('bm25','dense','fusion')}
            gold_spans=set(annotation['spans'])
            top['annotated']=[r for r in pool if int(r.ident.split(':')[0]) in gold_spans][:4]
            scores={}
            hits=evidence(doc,annotation,top)
            for retriever,chosen in top.items():
                for mode,(answer,confidence) in read(q,chosen,models).items():
                    arm=retriever+'_'+mode
                    prediction=answer if confidence>=bounds[mode] else UNKNOWN
                    metric=measure(prediction,annotation['choice'],hits[retriever]['any_source'])
                    scores[arm]=dict(metric,proposal=answer,margin=round(confidence,8),
                                     support=hits[retriever]['any_source'])
            results.append(dict(id=doc['id'],hypothesis=tag,reused_document=doc['id'] in old_docs,
                                label=annotation['choice'],metrics=scores))
    return dict(thresholds=bounds,rows=results)

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Dense(sys.argv[2])),indent=2))

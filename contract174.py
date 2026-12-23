"""Evaluate an abstaining shared classifier with separately decoded evidence."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier

from contract172 import Dense,HYPOTHESES,choice,evidence,rankings,windows
from contract173 import partition,training
from finqa158 import lexical

SEED=17429
GRID=(.4,.5,.6,.7,.8,.9,.95,1.01)
NO='NotMentioned'

def bm_docs(query,rows):
    bm=lexical(query,rows)
    return [rows[j] for j in sorted(range(len(rows)),key=lambda i:(-bm[i],i))[:4]]

def terms_for_read(rows):
    return ' || '.join(d.text for d in rows)

def train_labels(data):
    models={}
    for h in HYPOTHESES:
        x=[]
        y=[]
        query=data['labels'][h]['hypothesis']
        for d in data['documents']:
            selected=bm_docs(query,list(windows(d)))
            x.append(terms_for_read(selected))
            y.append(choice(d,h)['choice'])
        vec=TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=16000,sublinear_tf=True)
        clf=OneVsRestClassifier(LogisticRegression(solver='liblinear',class_weight='balanced',random_state=SEED))
        clf.fit(vec.fit_transform(x),y)
        models[h]=vec,clf
    return models

def prepare(doc,h,span_models):
    pool=list(windows(doc))
    vec,clf=span_models[h]
    probabilities=clf.predict_proba(vec.transform([r.text for r in pool]))[:,1]
    order=sorted(range(len(pool)),key=lambda i:(-probabilities[i],i))
    return pool,dict(zip(pool,probabilities,strict=True)),[pool[i] for i in order[:4]]

def classify(h,rows,model,span_score):
    vec,clf=model[h]
    p=clf.predict_proba(vec.transform([terms_for_read(rows)]))[0]
    index=int(p.argmax())
    return str(clf.classes_[index]),float(p[index]),max((float(span_score[r]) for r in rows),default=0.)

def measure(predicted,actual,has_support):
    return dict(exact=predicted==actual,asserted=predicted!=NO,
        wrong_assertion=predicted!=NO and predicted!=actual,
        unsupported_assertion=predicted!=NO and not has_support,
        evidence_correct=predicted==actual and predicted!=NO and has_support)

def decision(p,threshold,guard):
    label,confidence,support=p
    score=min(confidence,support) if guard else confidence
    return label if score>=threshold else NO

def choose_threshold(examples,guard):
    scores=[]
    for threshold in GRID:
        totals=Counter()
        for p,label,flag in examples:
            response=decision(p,threshold,guard)
            row=measure(response,label,flag)
            totals.update(row)
            totals['unknown']+=label==NO
            totals['unknown_assertions']+=label==NO and row['asserted']
        # Conservative utility selected on official dev only. Counts and
        # grid are fixed before accessing held-out test labels.
        candidate=(totals['unknown_assertions']<=.2*totals['unknown'],
                   totals['evidence_correct']-2*totals['wrong_assertion'],
                   -totals['unsupported_assertion'],threshold)
        scores.append(candidate)
    return max(scores)[-1]

def run(archive,dense):
    train=partition(archive,'train')
    dev=partition(archive,'dev')
    test=partition(archive,'test')
    vecs=training(train)
    labels=train_labels(train)
    examples=[]
    for d in dev['documents']:
        for h in HYPOTHESES:
            _,spans,selected=prepare(d,h,vecs)
            annot=choice(d,h)
            p=classify(h,selected,labels,spans)
            details=evidence(d,annot,{'selected':selected})['selected']
            examples.append((p,annot['choice'],details['any_source']))
    cutoffs={m:choose_threshold(examples,m=='guard') for m in ('confidence','guard')}
    previously={r['id'] for n in (172,173) for r in
                json.loads(Path(__file__).with_name(f'contract{n}.json').read_text())}
    out=[]
    for d in sorted(test['documents'],key=lambda x:hashlib.sha256(f'{SEED}:{x["id"]}'.encode()).digest()):
        if d['id'] in previously:
            continue
        for h in HYPOTHESES:
            pool,spans,selected=prepare(d,h,vecs)
            variants=rankings(test['labels'][h]['hypothesis'],pool,dense)
            variants={'bm25':variants['bm25'],'dense':variants['dense'],'trained':selected}
            annot=choice(d,h)
            marks=evidence(d,annot,variants)
            rows={}
            for m,ds in variants.items():
                p=classify(h,ds,labels,spans)
                for mode in ('raw','confidence','guard'):
                    result=p[0] if mode=='raw' else decision(p,cutoffs[mode],mode=='guard')
                    rows[m+'_'+mode]=measure(result,annot['choice'],marks[m]['any_source'])
            out.append(dict(id=d['id'],hypothesis=h,label=annot['choice'],metrics=rows))
    return dict(thresholds=cutoffs,rows=out)

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Dense(sys.argv[2])),indent=2))

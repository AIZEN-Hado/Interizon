import re,json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from relation75 import parse,examples,PAIRS,score,fit
from matched76 import matched

PRINT=set('book page poster sign board card postcard tag signpost menu leaflet pamphlet note screen newspaper advertisement plaque label banner document brochure placard display'.split())
SPEECH=set('phone microphone audience stage crowd listener doorway balcony podium radio call meeting room distance'.split())

def media(tail,strict):
    relation=parse(tail)
    words=set(re.findall('[a-z]+',tail.lower()))
    if words & PRINT:
        return '?'
    if strict and not words & SPEECH:
        return '?'
    return relation.subject

def train(rows,analyzer):
    vec=TfidfVectorizer(analyzer=analyzer,ngram_range=(2,4) if analyzer=='char' else (1,2))
    model=LogisticRegression(C=4,solver='liblinear',random_state=77)
    model.fit(vec.fit_transform([s for s,g in rows]),[g!='?' for s,g in rows])
    def infer(s):
        return parse(s).subject if model.predict(vec.transform([s]))[0] else '?'
    return infer

def evaluate(groups):
    results={}
    for i,tests in enumerate(groups):
        rows=[row for j,p in enumerate(PAIRS) if i!=j for row in list(examples(p))+list(matched(p))]
        word=train(rows,'word')
        char=train(rows,'char')
        typed=fit([(parse(t),g!='?') for t,g in rows],True)
        for tail,gold in tests:
            for method,pred in [('word',word(tail)),('char',char(tail)),('typed',typed(parse(tail))),
                                ('strict',media(tail,True)),('permissive',media(tail,False))]:
                score(results,method,tail,gold,pred)
    return results

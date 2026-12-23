"""Train clause evidence rankers on the official development boundary."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from contract172 import Dense,HYPOTHESES,choice,evidence,rankings,windows

SEED=17341
TEST=40

def partition(path,name):
    with ZipFile(path) as z:
        return json.loads(z.read(f'contract-nli/{name}.json'))

def training(data):
    fitted={}
    for h in HYPOTHESES:
        texts=[]
        labels=[]
        for doc in data['documents']:
            refs=set(choice(doc,h)['spans'])
            for row in windows(doc):
                span=int(row.ident.split(':')[0])
                texts.append(row.text)
                labels.append(int(span in refs and len(doc['text'][slice(*doc['spans'][span])].split())<=80))
        transform=TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=18000,sublinear_tf=True)
        x=transform.fit_transform(texts)
        classifier=LogisticRegression(solver='liblinear',class_weight='balanced',random_state=SEED)
        classifier.fit(x,labels)
        fitted[h]=(transform,classifier)
    return fitted

def sample(data):
    prior={r['id'] for r in json.loads(Path(__file__).with_name('contract172.json').read_text())}
    docs=sorted((d for d in data['documents'] if d['id'] not in prior),key=lambda d:
        sha256(f'{SEED}:{d["id"]}'.encode()).digest())[:TEST]
    return [(doc,HYPOTHESES[int.from_bytes(sha256(f'{doc["id"]}:{SEED}'.encode()).digest()[:1])%2])
            for doc in docs]

def run(path,dense):
    models=training(partition(path,'train'))
    test=partition(path,'test')
    results=[]
    for doc,h in sample(test):
        query=test['labels'][h]['hypothesis']
        candidates=list(windows(doc))
        variants=rankings(query,candidates,dense)
        transform,classifier=models[h]
        scores=classifier.decision_function(transform.transform([r.text for r in candidates]))
        ranking=sorted(range(len(candidates)),key=lambda j:(-scores[j],j))
        variants['trained_span']=[candidates[j] for j in ranking[:4]]
        labels=choice(doc,h)
        results.append(dict(id=doc['id'],hypothesis=h,label=labels['choice'],
                            methods=evidence(doc,labels,variants)))
    return results

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Dense(sys.argv[2])),indent=2))

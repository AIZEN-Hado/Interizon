"""Ablate numeric and scope features on disjoint dialogue utterances."""
import json
from pathlib import Path
import sys

from dialogue180 import LABEL,metrics,normalized,training
from roles181 import pairfeatures
from stance175 import Model

SETTINGS=('lexical','numeric','role_only','full')

def sample(test):
    root=Path(__file__).resolve().parent
    prior={r['id'] for key in ('dialogue180','roles181')
           for r in json.loads((root/f'{key}.json').read_text())['rows']}
    spoken={normalized(row[k]) for row in test if row['id'] in prior
            for k in ('sentence1','sentence2')}
    return [r for r in test if r['id'] not in prior and
            all(normalized(r[k]) not in spoken for k in ('sentence1','sentence2'))]

def features(row,variant):
    baseline=pairfeatures(row,'lexical')
    if variant=='lexical':
        return baseline
    all_features=pairfeatures(row,'slots')
    if variant=='numeric':
        baseline.update((k,all_features[k]) for k in ('two_numbers','changing_number'))
        return baseline
    if variant=='role_only':
        return {k:v for k,v in all_features.items() if k not in ('two_numbers','changing_number')}
    return all_features

def run(dev,test):
    cases=sample(test)
    fit=training(dev,cases)
    target=[LABEL[a['label']] for a in fit]
    guesses={}
    for variant in SETTINGS:
        model=Model([features(x,variant) for x in fit],target)
        probabilities=model.probabilities([features(x,variant) for x in cases])
        guesses[variant]=[max(sorted(x),key=x.__getitem__) for x in probabilities]
    result=[]
    for i,row in enumerate(cases):
        label=LABEL[row['label']]
        result.append(dict(id=row['id'],label=label,kind=row['dtype'],
                    guesses={m:y[i] for m,y in guesses.items()},
                    scores={m:metrics(y[i],label) for m,y in guesses.items()}))
    return dict(n_train=len(fit),rows=result)

if __name__=='__main__':
    print(json.dumps(run(*(json.loads(Path(x).read_text()) for x in sys.argv[1:3])),indent=2))

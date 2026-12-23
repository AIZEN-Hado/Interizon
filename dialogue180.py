"""External conversational NLI transfer and an in-domain simple control."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from contract173 import partition
from finqa158 import Doc
from stance175 import Model,features,read,train

SEED=18039
N=400
LABEL={'positive':'Entailment','negative':'Contradiction','neutral':'NotMentioned'}
UNKNOWN='NotMentioned'

def sample(data):
    counts=Counter()
    chosen=[]
    for pair in sorted(data,key=lambda r:sha256(f'{SEED}:{r["id"]}'.encode()).digest()):
        label=pair['label']
        if counts[label]<N:
            counts[label]+=1
            chosen.append(pair)
        if sum(counts.values())==N*len(LABEL):
            break
    assert counts==dict.fromkeys(LABEL,N)
    return chosen

def normalized(text):
    return ' '.join(text.casefold().split())

def training(dev,test):
    forbidden={normalized(row[key]) for row in test for key in ('sentence1','sentence2')}
    admitted=[row for row in dev if not forbidden & {
               normalized(row['sentence1']),normalized(row['sentence2'])}]
    assert len(admitted)>=1000
    return admitted

def metrics(prediction,truth):
    return dict(exact=prediction==truth,asserted=prediction!=UNKNOWN,
                wrong_assertion=prediction!=UNKNOWN and prediction!=truth,
                false_support=truth=='Contradiction' and prediction=='Entailment',
                missed_conflict=truth=='Contradiction' and prediction!='Contradiction')

def run(archive,dev_path,test_path):
    target=sample(json.loads(Path(test_path).read_text()))
    data=training(json.loads(Path(dev_path).read_text()),target)
    adapted=Model([features(x['sentence2'],x['sentence1']) for x in data],[LABEL[x['label']] for x in data])
    zero=train(partition(archive,'train'))
    frozen=json.loads(Path(__file__).with_name('stance175.json').read_text())['thresholds']
    rows=[]
    for x in target:
        query=x['sentence2']
        doc=Doc('premise',x['sentence1'])
        predicted={}
        estimates=read(query,[doc],zero)
        for m,(label,conf) in estimates.items():
            predicted['contract_raw_'+m]=label
            predicted['contract_guard_'+m]=label if conf>=frozen[m] else UNKNOWN
        estimate=adapted.probabilities([features(query,doc.text)])[0]
        labels=sorted(estimate,key=lambda c:(-estimate[c],c))
        picked,alt=labels[:2]
        predicted['adapted']=picked
        predicted['adapted_guard']=picked if estimate[picked]-estimate[alt]>=.25 else UNKNOWN
        label=LABEL[x['label']]
        rows.append(dict(id=x['id'],label=label,subset=x['dtype'],
                         metrics={m:metrics(out,label) for m,out in predicted.items()}))
    return dict(training_rows=len(data),rows=rows)

if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:4]),indent=2))

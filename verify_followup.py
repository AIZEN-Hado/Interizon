"""Replay the two independent follow-ups and the simulation in sequence."""
import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES='',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')

from anchors138 import run_case as anchor_case, select_cases
from audit138 import packets
from bridge139 import fresh_cases, run_case as bridge_case
from delaybank140 import run as run_bank
from delaygate141 import run as run_gate
from delayshift142 import run as run_shift
from delaysplit143 import run as run_split
from long120 import Dense
from reader121 import Extractive

ROOT=Path(__file__).resolve().parent

def saved(name):
    return json.loads((ROOT/f'{name}.json').read_text())

def verify(corpus,dense,reader,full):
    assets=saved('asset120')
    for label,path in [('corpus',corpus),('dense/model.onnx',dense/'model.onnx'),
                       ('dense/tokenizer.json',dense/'tokenizer.json'),
                       ('reader/model.onnx',reader/'model.onnx'),
                       ('reader/tokenizer.json',reader/'tokenizer.json')]:
        with path.open('rb') as source:
            assert file_digest(source,'sha256').hexdigest()==assets[label]['sha256'],label
    data=json.loads(corpus.read_text())
    model=Dense(dense)
    answerer=Extractive(reader)
    a=saved('anchors138')
    b=saved('bridge139')
    anchor_cases=list(select_cases(data))
    bridge_cases=list(fresh_cases(data))
    assert [c['question_id'] for c in anchor_cases]==[r['id'] for r in a['rows']]
    assert [c['question_id'] for c,_ in bridge_cases]==[r['id'] for r in b['rows']]
    assert not {r['id'] for r in a['rows']}&{r['id'] for r in b['rows']}
    for i in range(len(anchor_cases)) if full else (0,len(anchor_cases)-1):
        assert anchor_case(anchor_cases[i],model)[0]==a['rows'][i]
    for i in range(len(bridge_cases)) if full else (0,len(bridge_cases)-1):
        case,kind=bridge_cases[i]
        assert bridge_case(case,kind,model,answerer,b['threshold'])[0]==b['rows'][i]
    groups={(ident,letter):(packet['variants'][letter],method)
            for packet,ident,methods in packets(data,a) for letter,method in zip('AB',methods)}
    audit=saved('audit138')
    assert len(audit)==len(groups)
    for row in audit:
        variants,method=groups[row['id'],row['arm']]
        assert row['method']==method
        assert bool(row['spans'])==row['sufficient']
        for span in row['spans']:
            text=variants[span['slot']-1]['text']
            assert 0<=span['start']<span['end']<=len(text)
            assert sha256(text[span['start']:span['end']].encode()).hexdigest()==span['sha256']
    print('Independent split, scores and blinded audit offsets verified',flush=True)
    for name,run in [('delaybank140',run_bank),('delaygate141',run_gate),
                     ('delayshift142',run_shift),('delaysplit143',run_split)]:
        assert run()==saved(name),name
        print(f'{name} deterministic counters reproduced',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('corpus',type=Path)
    p.add_argument('dense',type=Path)
    p.add_argument('reader',type=Path)
    p.add_argument('--full',action='store_true')
    a=p.parse_args()
    verify(a.corpus,a.dense,a.reader,a.full)

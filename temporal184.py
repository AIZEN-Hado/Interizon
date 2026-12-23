"""Separate relevance from stance, calibrated without replay outcomes."""
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

from dialogue180 import LABEL,normalized,training
from long120 import Dense
from roles182 import features
from stance175 import Model
from temporal183 import C,P,U,decide,rankings,sample,scenarios

SEED=18431
GRID=(.35,.45,.55,.65,.75,.85,.95,1.01)
REL='related'

def split(base):
    fit,calibration=[],[]
    for row in base:
        token=sha256(f'{SEED}:{normalized(row["sentence2"])}'.encode()).digest()
        (calibration if token[0]%5==0 else fit).append(row)
    cal_text={normalized(r[k]) for r in calibration for k in ('sentence1','sentence2')}
    clean=[r for r in fit if not cal_text & {normalized(r['sentence1']),normalized(r['sentence2'])}]
    assert len(clean)>5000
    return clean,calibration

def models(fit):
    x=[features(a,'numeric') for a in fit]
    y=[LABEL[a['label']] for a in fit]
    return (Model(x,y),Model(x,[REL if b!=U else U for b in y]),
            Model([a for a,b in zip(x,y) if b!=U],[b for b in y if b!=U]))

def scores(fit,rows):
    xs=[features(r,'numeric') for r in rows]
    j,rel,pol=(m.probabilities(xs) for m in fit)
    out={}
    for row,joint,related,polarity in zip(rows,j,rel,pol,strict=True):
        raw=max(sorted(joint),key=joint.__getitem__)
        best=max(sorted(polarity),key=polarity.__getitem__)
        out[row['id']]=dict(raw=(raw,1.),joint=(raw,joint[raw]),
                            staged=(best,related[REL]*polarity[best]))
    return out

def label(score,threshold):
    return score[0] if score[1]>=threshold else U

def calibrate(examples,values):
    choices={'raw':0.}
    for arm in ('joint','staged'):
        def quality(cut):
            correct=unsafe=unknown=neutral=0
            for row in examples:
                pred=label(values[row['id']][arm],cut)
                gold=LABEL[row['label']]
                unsafe+=pred!=U and pred!=gold
                unknown+=pred!=U and gold==U
                correct+=pred!=U and pred==gold
                neutral+=gold==U
            return unknown<=.15*neutral,correct-2*unsafe,-unsafe,cut
        choices[arm]=max(GRID,key=quality)
    return choices

def run(dev,test,dense_dir):
    used={r['anchor'] for r in json.loads(Path(__file__).with_name('temporal183.json').read_text())}
    groups=sample(test,SEED,used)
    assert len(groups)==64
    held=[row for _,g in groups for ls in g.values() for row in ls]
    base,cal=split(training(dev,held))
    fit=models(base)
    bounds=calibrate(cal,scores(fit,cal))
    values=scores(fit,held)
    rnd=random.Random(SEED)
    dense=Dense(dense_dir)
    out=[]
    for text,group in groups:
        ids={p['id']:p for rows in group.values() for p in rows}
        emb=dense.embed([text]+[x['sentence1'] for x in ids.values()])
        similar=dict(zip(ids,emb[1:]@emb[0],strict=True))
        for kind,events,time,known,gold in scenarios(text,group,rnd):
            active=[e for e in events if e.effective<=time and e.private_order<=known and e.speaker=='self']
            arms=rankings(text,active,similar)
            target,proof=decide(active,lambda e:LABEL[e.pair['label']])
            assert target==gold
            result={}
            for retriever,selected in arms.items():
                for arm,cut in bounds.items():
                    pred,refs=decide(selected,lambda e:label(values[e.pair['id']][arm],cut))
                    result[retriever+'_'+arm]=dict(exact=pred==gold,emitted=pred!=U,
                        false_support=gold in (C,'Conflict') and pred==P,
                        unsupported=gold==U and pred!=U,conflict_hit=gold=='Conflict' and pred=='Conflict',
                        determined_exact=gold!=U and gold==pred,receipt=tuple(refs)==proof)
            out.append(dict(anchor=sha256(text.encode()).hexdigest()[:20],
                            kind=kind,gold=gold,metrics=result))
    return dict(n_train=len(base),n_cal=len(cal),thresholds=bounds,rows=out)

if __name__=='__main__':
    print(json.dumps(run(*(json.loads(Path(p).read_text()) for p in sys.argv[1:3]),sys.argv[3]),indent=2))

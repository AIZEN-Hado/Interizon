"""Calibrate update decisions on whole replays, with distinct-source corroboration."""
from collections import Counter,defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys

from dialogue180 import LABEL,normalized,training
from long120 import Dense
from roles182 import features
from stance175 import Model
from temporal183 import CAP,C,P,U,rankings

SEED=18837
N_CAL=36
HI=(.45,.55,.65,.75,.85,.95,1.01)
LO=(.35,.45,.55,.65)

@dataclass(frozen=True)
class Event:
    pair:dict
    effective:int
    private_order:int
    speaker:str='self'

def prior():
    root=Path(__file__).resolve().parent
    ids={r['id'] for f in ('dialogue180','roles181','roles182')
         for r in json.loads((root/f'{f}.json').read_text())['rows']}
    anchors=set()
    for f in ('temporal183','temporal184'):
        rows=json.loads((root/f'{f}.json').read_text())
        anchors.update(r['anchor'] for r in (rows['rows'] if isinstance(rows,dict) else rows))
    return ids,anchors

def grouping(rows,ignored_ids,ignored_anchors):
    groups=defaultdict(lambda:defaultdict(dict))
    for row in rows:
        q=row['sentence2']
        if (row['id'] not in ignored_ids and sha256(q.encode()).hexdigest()[:20] not in ignored_anchors
                and len(row['sentence1'].split())<=80):
            groups[q][row['label']].setdefault(normalized(row['sentence1']),row)
    return [(q,{k:list(v[k].values()) for k in LABEL}) for q,v in sorted(
        groups.items(),key=lambda x:sha256(f'{SEED}:{x[0]}'.encode()).digest())
            if all(len(v[k])>=2 for k in LABEL)]

def cases(group):
    a,b=group['positive'][:2]
    c,d=group['negative'][:2]
    p,q=group['neutral'][:2]
    neutral=[Event(p,5,5),Event(q,6,6),Event(p,6,7)]
    yield 'single_update',[Event(a,3,1),Event(c,5,4),*neutral],C
    yield 'double_update',[Event(a,3,1),Event(c,5,3),Event(d,5,4),*neutral],C
    yield 'conflict',[Event(a,5,1),Event(c,5,2),*neutral],'Conflict'
    yield 'double_conflict',[Event(a,5,1),Event(b,5,2),Event(c,5,3),Event(d,5,4),*neutral],'Conflict'
    yield 'late_report',[Event(a,4,1),Event(b,4,2),Event(c,6,20),*neutral],P
    yield 'not_applicable',[Event(a,4,1,'peer'),Event(c,7,4),*neutral],U

def resolve(rows,scores,arm,high,low):
    epochs=defaultdict(lambda:defaultdict(dict))
    for item in rows:
        predicted=scores[item.pair['id']]
        choice=max(sorted(predicted),key=predicted.__getitem__)
        if choice!=U:
            key=normalized(item.pair['sentence1'])
            bucket=epochs[item.effective][choice]
            conf=predicted[choice]
            prior=bucket.get(key,(0.,''))
            if conf>prior[0]:
                bucket[key]=(conf,item.pair['id'])
    for tick,counts in sorted(epochs.items(),reverse=True):
        verified={}
        for stance,items in counts.items():
            candidates=sorted(items.values(),reverse=True)
            # A duplicate phrase can provide at most one witness.
            if candidates and candidates[0][0]>=high:
                verified[stance]=(candidates[0][1],)
            elif arm=='corroborate' and len(candidates)>=2 and candidates[1][0]>=low:
                verified[stance]=tuple(row[1] for row in candidates[:2])
        if verified:
            contents=tuple(sorted({r for ls in verified.values() for r in ls}))
            state=next(iter(verified)) if len(verified)==1 else 'Conflict'
            return state,contents
    return U,()

def decisions(groups,dense,fit):
    out=[]
    for query,group in groups:
        pool={p['id']:p for rows in group.values() for p in rows[:2]}
        emb=dense.embed([query]+[p['sentence1'] for p in pool.values()])
        sim=dict(zip(pool,emb[1:]@emb[0],strict=True))
        probabilities=dict(zip(pool,fit.probabilities(
             [features(p,'numeric') for p in pool.values()]),strict=True))
        for kind,events,gold in cases(group):
            visible=[e for e in events if e.speaker=='self' and e.effective<=6 and e.private_order<=8]
            selected=rankings(query,visible,sim)
            out.append(dict(anchor=sha256(query.encode()).hexdigest()[:20],kind=kind,gold=gold,
                            selected=selected,probabilities=probabilities))
    return out

def tune(rows,arm,retriever):
    choices=[(h,l) for h in HI for l in LO if l<=h] if arm=='corroborate' else [(h,h) for h in HI]
    def quality(config):
        h,l=config
        correct=wrong=claim=unknown=0
        for row in rows:
            actual,_=resolve(row['selected'][retriever],row['probabilities'],arm,h,l)
            gold=row['gold']
            correct+=actual==gold and gold!=U
            wrong+=actual!=gold and actual!=U
            claim+=actual!=U and gold==U
            unknown+=gold==U
        return claim<=.20*unknown,correct-2*wrong,correct,-wrong,h,l
    return max(choices,key=quality)

def run(dev,test,dense_dir):
    ids,anchors=prior()
    testgroups=grouping(test,ids,anchors)
    calgroups=grouping(dev,ids,anchors|{sha256(q.encode()).hexdigest()[:20] for q,_ in testgroups})[:N_CAL]
    assert len(calgroups)==N_CAL and len(testgroups)>=24
    held=[r for group in (testgroups,calgroups) for _,g in group for rows in g.values() for r in rows]
    fit=training(dev,held)
    model=Model([features(r,'numeric') for r in fit],[LABEL[r['label']] for r in fit])
    dense=Dense(dense_dir)
    calibration=decisions(calgroups,dense,model)
    trials=decisions(testgroups,dense,model)
    modes={}
    for retrieval in ('recency','temporal_bm25','dense'):
        for arm in ('single','corroborate'):
            modes[retrieval,arm]=tune(calibration,arm,retrieval)
    out=[]
    for row in trials:
        indicators={}
        for (retriever,arm),(hi,lo) in modes.items():
            st,proof=resolve(row['selected'][retriever],row['probabilities'],arm,hi,lo)
            gold=row['gold']
            indicators[retriever+'_'+arm]=dict(predict=st,n_refs=len(proof),exact=st==gold,
                correct_determinate=st==gold and gold!=U,wrong_determinate=st!=gold and st!=U,
                false_support=st==P and gold in (C,'Conflict'),unsupported=gold==U and st!=U,
                conflict_hit=st==gold=='Conflict')
        out.append(dict(anchor=row['anchor'],kind=row['kind'],gold=row['gold'],metrics=indicators))
    return dict(n_fit=len(fit),n_dev=len(calibration),
                thresholds={r+'_'+a:v for (r,a),v in modes.items()},rows=out)

if __name__=='__main__':
    print(json.dumps(run(*(json.loads(Path(p).read_text()) for p in sys.argv[1:3]),sys.argv[3]),indent=2))

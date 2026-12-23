"""Fixed-threshold causal diagnosis for stale accepted evidence."""
from collections import Counter
import json
from pathlib import Path
import sys

from dialogue180 import training
from long120 import Dense
from roles182 import features
from stance175 import Model
from temporal188 import C,P,U,decisions,grouping,prior,resolve

HI=.65
LO=.55
VETO=.32

def assess(row,retriever,arm,guard):
    visible=row['selected'][retriever]
    prob=row['probabilities']
    value,ids=resolve(visible,prob,arm,HI,LO)
    contested=False
    if value in (C,P):
        winning=max(e.effective for e in visible if e.pair['id'] in ids)
        opposite=C if value==P else P
        contested=any(e.effective>=winning and e.pair['id'] not in ids and
                      prob[e.pair['id']][opposite]>=VETO for e in visible)
        if guard and contested:
            value=U
    gold=row['gold']
    return dict(n=1,exact=value==gold,correct=gold!=U and value==gold,
                wrong=value!=U and value!=gold,false_support=value==P and gold in (C,'Conflict'),
                unknown_issued=gold==U and value!=U,conflict=value==gold=='Conflict',
                contested=contested)

def run(dev,test,modeldir):
    ids,anchors=prior()
    groups=grouping(test,ids,anchors)
    held=[r for _,g in groups for ls in g.values() for r in ls]
    devgroups=grouping(dev,ids,anchors|{r['anchor'] for r in json.loads(
        Path(__file__).with_name('temporal188.json').read_text())['rows']})[:36]
    extra=[r for _,g in devgroups for ls in g.values() for r in ls]
    fit=training(dev,held+extra)
    # The same feature/model family used in 188. The train exclusion
    # is at least as strict for the test set; the diagnostic does not
    # fit thresholds or claim a new held-out test.
    from dialogue180 import LABEL
    model=Model([features(r,'numeric') for r in fit],[LABEL[r['label']] for r in fit])
    scenarios=decisions(groups,Dense(modeldir),model)
    totals={}
    for row in scenarios:
        for retriever in ('recency','temporal_bm25','dense'):
            for name,arm,guard in [('single','single',False),('corroborate','corroborate',False),
                                   ('veto','corroborate',True)]:
                key=retriever+'_'+name
                totals.setdefault(key,{}).setdefault(row['kind'],Counter()).update(
                    assess(row,retriever,arm,guard))
    return dict(n_fit=len(fit),groups=len(groups),metrics=totals)

if __name__=='__main__':
    print(json.dumps(run(*(json.loads(Path(p).read_text()) for p in sys.argv[1:3]),sys.argv[3]),indent=2))

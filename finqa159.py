"""Greedy facet coverage under the same FinQA four-document budget."""
from collections import Counter
from hashlib import sha256
import json
from math import log
from pathlib import Path
import re
import sys

from finqa158 import CAP,Dense,assess,docs,program,ranked
from long120 import terms

SEED=15929
N=24
YEARS=re.compile(r'\b(?:19|20)\d\d\b')
STOP=set("""the a an in of and for to total what how did was were
              change more less year years from between percentage percent
              amount difference sum average calculate by during""".split())

def sample(data):
    used={r['id'] for r in json.loads(Path(__file__).with_name('finqa158.json').read_text())}
    groups={1:[],2:[]}
    for c in sorted(data,key=lambda r:sha256(f'{SEED}:{r["id"]}'.encode()).digest()):
        key=min(2,len(program(c['qa']['program'])))
        if c['id'] not in used and key and len(groups[key])<N:
            groups[key].append(c)
    assert all(len(group)==N for group in groups.values())
    return groups[1]+groups[2]

def coverage(question,pool,rank,semantic):
    qyears=set(YEARS.findall(question))
    qwords=set(terms(question))-qyears-STOP
    vocab=[set(terms(d.text)) for d in pool]
    freqs=Counter(t for words in vocab for t in words if t in qwords)
    weights={t:log((len(pool)+1)/(n+.5)) for t,n in freqs.items()}
    rectified=float(max(semantic)-min(semantic))
    relevance=[float((x-min(semantic))/max(1e-9,rectified)) for x in semantic]
    outcomes={}
    for name,yr_weight in (('facets_only',0.),('facets_period',.18)):
        picked=[]
        seen=set()
        available=set(range(len(pool)))
        for _ in range(min(len(pool),CAP)):
            def score(i):
                words=vocab[i]
                new=sum(weights[t] for t in (qwords&words)-seen if t in weights)
                year=len((qyears&words)-seen)/max(1,len(qyears))
                duplicate=max((len(words&vocab[j])/max(1,len(words|vocab[j]))
                               for j in picked),default=0.)
                return relevance[i]+.24*new/max(1,sum(weights.values()))+yr_weight*year-.12*duplicate,-i
            i=max(available,key=score)
            picked.append(i)
            available.remove(i)
            seen.update(vocab[i])
        outcomes[name]=[pool[i] for i in picked]
    return outcomes

def run(data,dense):
    return [dict(assess(case,ranked(case['qa']['question'],docs(case),dense,coverage)),
                 explicit_periods=len(set(YEARS.findall(case['qa']['question']))))
            for case in sample(data)]

if __name__=='__main__':
    print(json.dumps(run(json.loads(Path(sys.argv[1]).read_text()),Dense(sys.argv[2])),indent=2))

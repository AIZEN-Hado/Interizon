"""Frozen evaluation of same-speaker preference frames on a fresh slice."""
import json,re,sys
from collections import Counter
from pathlib import Path
from bilateral import bilateral
from parser115 import expanded
from pref_sample import sample

START,STOP=1210,1246
DIRECT=re.compile(r"^i (really |also )?(?P<verb>love|like|enjoy|prefer|hate|dislike|don't like|do not like) (?P<target>.+)$")

def rule(s,actor):
    x=bilateral(s,actor,0)
    return (x[0][-1],x[1]) if x else None

def bound(s,actor):
    if re.match(r'^\s*i\b',s,re.I):
        x=expanded(re.sub(r'^\s*i\b','speaker',s,count=1,flags=re.I))
        if x and x[0]=='pref':
            return x[2],1 if x[3]=='yes' else 2
    return rule(s,actor)

def span(s,actor):
    s=' '.join(s.strip().casefold().replace('’',"'").split()).rstrip(".!")
    if re.search(r'[?":“”]|\b(?:would|if|unless|said|told|used to|said that|might)\b',s):
        return None
    m=DIRECT.fullmatch(s)
    if not m:
        return None
    target=m['target']
    if len(target.split())>14 or re.match(r'^(it|them|that|those|these|this|there|how|when|myself|to|what)\b',target):
        return None
    if re.search(r'\b(?:because|except|but|so)\b|[;,.]',target):
        return None
    return target,2 if m['verb'] in ("hate","dislike","don't like","do not like") else 1

def audit(data,labels,*,start=START,stop=STOP,extra=()):
    gold={int(k):tuple(v) for k,v in labels.items()}
    assert gold and set(gold)<=set(range(start,stop))
    scores={}
    failures={}
    for name,fn in [('bilateral',rule),('bound',bound),('span',span),*extra]:
        out=scores[name]=Counter(n=stop-start,gold=len(gold))
        failures[name]=[]
        for i in range(start,stop):
            *_,actor,text=data[i]
            pred=fn(text,actor)
            ref=gold.get(i)
            out.update(tp=bool(ref and pred==ref), fp=bool(pred and pred!=ref),
                       fn=bool(ref and pred!=ref), abstain=pred is None)
            if pred!=ref:
                failures[name].append([i,pred,ref])
    return dict(scores=scores,failures=failures)

if __name__=='__main__':
    print(json.dumps(audit(sample(sys.argv[1],True),json.loads(Path(sys.argv[2]).read_text())),indent=2))

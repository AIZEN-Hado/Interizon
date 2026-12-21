"""Conservative complement handling for preference extraction."""
import json,re,sys
from pathlib import Path
from natural118 import audit,span,sample,DIRECT

def clause(s,actor):
    existing=span(s,actor)
    if existing:
        return existing
    normalized=' '.join(s.casefold().replace('’',"'").strip().split()).rstrip('.!')
    if re.search(r'[?":“”]',normalized):
        return None
    normalized=re.sub(r"^(?:that's why|this is why|honestly|personally),? ","",normalized)
    m=DIRECT.fullmatch(normalized)
    if not m:
        return None
    target=re.split(r', (?:i|we|he|she|they)\b',m['target'],maxsplit=1)[0]
    if not re.match(r'^(?:how|when)\b',target) or not 4<=len(target.split())<=14:
        return None
    if re.search(r'\b(?:would|if|unless|said|told|used to|might)\b|[;,.]',target):
        return None
    if len(re.findall(r'\b(?:i|you|we|he|she|it|they|them|can|really|the|a|in|on)\b',target))>=len(target.split())-2:
        return None
    return target,2 if m['verb'] in ("hate","dislike","don't like","do not like") else 1

def run(path,labels):
    data=sample(path,True)
    return {name:audit(data,json.loads(Path(f).read_text()),start=a,stop=b,
                       extra=(('clause',clause),))
            for name,f,a,b in [('adaptation','gold118.json',1210,1246),('fresh',labels,1246,1272)]}
if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:]),indent=2))

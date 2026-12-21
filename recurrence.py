import sys,json
from collections import defaultdict
from pathlib import Path
from pref_sample import sample
def measure(path):
    data=sample(path,True)
    g={}
    for file in ['span_gold.json','transfer_gold.json']:
        g.update(json.loads(Path(file).read_text()))
    assert len(g)==49
    out={}
    for mode in ['exact','without_actor','last_token']:
        rows=defaultdict(set)
        keys=defaultdict(set)
        for i,v in g.items():
            c,turn,_,a,_=data[int(i)]
            key=(c,a,v)
            k=(c,None if mode=='without_actor' else a,v.startswith('!'),v.split()[-1] if mode=='last_token' else v)
            rows[k].add(turn)
            keys[k].add(key)
        out[mode]=dict(keys=len(rows),repeated=sum(len(x)>1 for x in rows.values()),
                       collisions=sum(len(x)>1 for x in keys.values()))
    return out
if __name__=='__main__':print(json.dumps(measure(sys.argv[1])))

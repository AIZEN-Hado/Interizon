import json,re,sys
from scope import audit,gate
from spans import PAT
from pref_sample import sample
from preference import preference
from pathlib import Path

def licensed(text,actor,t,pol=None,src='self'):
    s=' '.join(text.casefold().replace('’',"'").split())
    m=PAT.search(s)
    if not m or not actor:return None
    left=s[:m.start()].strip()
    if left and not re.fullmatch(r"(?:well|but|so|actually|also|yeah|honestly|and|wow|plus),?|that's why|(?:what can i say|i agree with you|hey \w+|in my free time),",left):return None
    return gate(text,actor,t,pol,src)

def compare(path,start,labels,methods=(preference,gate,licensed)):
    data=sample(path,True)
    gold={int(i):v for i,v in json.loads(Path(labels).read_text()).items()}
    assert gold and set(gold)<=set(range(start,start+200))
    out={}
    for f in methods:
        d=dict(gold=len(gold),hits=[],wrong=[],miss=[])
        for i in range(start,start+200):
            *_,a,s=data[i]
            y=gold.get(i)
            x=f(s,a,i)
            if x and y and x==( ('pref',a,y.lstrip('!')),2 if y.startswith('!') else 1):
                d['hits'].append(i)
            else:
                if x:d['wrong'].append(i)
                if y:d['miss'].append(i)
        out[f.__name__]=d
    return out
if __name__=='__main__':
    print(json.dumps(dict(replay=audit(licensed),sentence=compare(sys.argv[1],400,'span_gold.json'))))

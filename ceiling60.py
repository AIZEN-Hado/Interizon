from real59 import *
from preference import preference
from spans import spans,PAT
from bilateral import bilateral

def literal(s,a,i):
    p,_=spans(s,a)
    if not p:return None
    x=p[0]
    k=x[0][2]
    low=s.casefold().replace('’',"'")
    m=PAT.search(low)
    if not m or not re.fullmatch(r'(?:(?:and|but|also|so|well|wow|yeah|honestly|actually|plus)[, ]+)?',low[:m.start()].strip()+' ' if m.start() else ''):return None
    if re.search(r'\b(?:them|him|her|those|these|this|that|also)\b',k):return None
    if not low[m.end():].startswith(k):return None
    return x

def audit(path):
    data=sample(path,True)
    labels=json.loads(Path('gold59.json').read_text())
    out=Counter()
    failures={}
    for i in range(1000,1160):
        *_,a,s=data[i]
        g=labels.get(str(i))
        y=(('pref',a,g.lstrip('!')),2 if g.startswith('!') else 1) if g else None
        p,_=spans(s,a)
        x=preference(s,a,i)
        b=bilateral(s,a,i)
        control=b or (p[0] if p else None)
        options=set(p+[x,b])-{None}
        for name,items in [('v1',[x]),('provisional',[control]),('top3',p),('union',options),('literal',[literal(s,a,i)])]:
            if y and y in items:out[name+'_hit']+=1
            elif any(items):out[name+'_wrong']+=1
        if g and y not in options:
            failures[i]='wrong candidate' if options else 'no proposal'
    return dict(scores=out,failures=failures)
if __name__=='__main__':print(json.dumps(audit(sys.argv[1])))

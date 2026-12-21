from repeat57 import *
from spans import PAT

class Bound(Store):
    def occurrence(self,m,text):
        p=PAT.search(text.replace('’',"'").lower())
        if p:
            return next((v for v in m if v.start()>=p.end()),m[-1])
        return m[-1]

def dedup(e):
    end=e['span'][1]
    tail=e['text'][end:]
    clean=re.sub(r'\s*\('+re.escape(e['surface'])+r'\)\s*$','',tail,flags=re.I)
    return decide(dict(e,text=e['text'][:end]+clean))

def stress():
    d=Counter()
    for cls in (Store,Bound):
        db=cls(':memory:','provisional')
        for j in range(8):
            k='item'+str(j)
            s=f'About {k}, I love {k} — because it helps ({k})'
            q=db.add('Ada',1,'a',s)
            row=db.evidence('Ada',k,1,q)[0]
            want=s.index(k,s.index('love'))
            d[cls.__name__]+=int(row['span'][0]==want)
            if cls is Bound:d['first']+=int(s.index(k)==want)
        db.db.close()
    return d
if __name__=='__main__':print(json.dumps(dict(offset=trial(True,decide,Bound),both=trial(True,dedup,Bound),stress=stress())))

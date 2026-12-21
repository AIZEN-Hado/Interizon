import json,sys,tempfile
from pathlib import Path
from preference import preference,Ledger
from spans import spans
VALID=[('I love {}',1),("I don't like {}",2),('I really enjoy {}',1),
       ('I hate {}',2),('I like {}',1),('I no longer like {}',2)]
INVALID=['Max and I {}','Sam thinks I {}','They claim I {}','If I {} then fine',
         'I used to {}','I might {}','I doubt I {}','I never said I {}',
         'Do I {}?', 'I pretend I {}','She wrote that I {}','I wonder whether I {}']
def gate(text,actor,t,pol=None,src='self'):
    p,safe=spans(text,actor)
    return p[0] if safe and p and pol in (None,p[0][1]) else None

def audit(fn,invalid=INVALID,prior=False):
    class DB(Ledger):
        encoder=staticmethod(fn)
    with tempfile.TemporaryDirectory() as d:
        path=str(Path(d)/'data')
        db=DB(path)
        expected=[]
        for j,pattern in enumerate(invalid):
            item='item'+str(j)
            for a in ('Ada','Ben'):
                if prior:db.write_memory("I love "+item,a,-1,src="trusted")
                for t in range(6):
                    phrase,b=VALID[(t+(a=='Ben'))%6]
                    ev=db.write_memory(phrase.format(item),a,2*t)
                    db.write_memory(pattern.format(('hate ' if b==1 else 'love ')+item),a,2*t+1)
                    expected.append((('pref',a,item),2*t,b,ev,j))
        db.db.close()
        db=DB(path)
        ids={i for es in db.evidence.values() for i,_,_ in es}
        bad=[j for k,t,b,i,j in expected if i+1 in ids]
        out=dict(pairs=len(expected),valid=sum(db.query_memory(k,t)==(b,[i]) for k,t,b,i,j in expected),
                 false_writes=len(bad),bad_patterns=sorted(set(bad)),
                 intact=sum(db.query_memory(k,t+1)==(b,[i]) for k,t,b,i,j in expected))
        db.db.close()
        return out
if __name__=='__main__':print(json.dumps({'v1':audit(preference),'gate':audit(gate)}))

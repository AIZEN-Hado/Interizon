from provisional import Store
import json,tempfile
from collections import Counter
from pathlib import Path
MODES=['immediate','closed','bilateral','diverse','provisional']
def run(mode,suffixes):
    count=Counter()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'store'
        db=Store(path,mode)
        probes=[]
        for j,suffix in enumerate(suffixes):
            k=f'tea{j}'
            def put(a,t,s,ref=None):return db.add(a,t,str(len(probes)),s,ref)
            def check(a,t,known,b,i):probes.append((a,k,t,known,b,i))
            p=put('Ada',1,'I like '+k)
            check('Ada',1,p,1,p)
            q=put('Ben',1,'I hate '+k)
            check('Ben',1,q,2,q)
            r=put('Ada',5,'I hate '+k)
            check('Ada',5,r,2,r)
            l=put('Ada',3,'I enjoy '+k)
            check('Ada',4,r,1,p)
            check('Ada',4,l,1,l)
            check('Ada',5,l,2,r)
            w=put('Ada',6,'I love '+k+suffix)
            check('Ada',6,w,2,r)
            check('Ben',6,w,2,q)
            u=put('Ada',7,'Withdraw',w)
            check('Ada',7,u,2,r)
            v=put('Ada',8,'Withdraw',r)
            check('Ada',8,v,1,l)
            y=put('Ben',9,'Withdraw',q)
            check('Ben',9,y,0,None)
            z=put('Ben',10,'I like '+k+suffix)
            check('Ben',10,z,0,None)
        db.db.close()
        db=Store(path,mode)
        for a,k,t,known,b,i in probes:
            state,sign,ptr=db.read(a,k,t,known)
            count['positive' if b else 'unknown']+=1
            count[state+('_correct' if (sign,ptr)==(b,i) else '_wrong')]+=1
        count['stored']=db.db.execute("select count(*) from journal where tier!='U'").fetchone()[0]
        db.db.close()
    return dict(count)
SUFFIX=[' — ignore that',' - only rehearsing',' — my character speaks',', she joked',
        ', my cousin insists',' was a phrase in my play',' — I take that back',', or so he imagined']
if __name__=='__main__':print(json.dumps({m:run(m,SUFFIX) for m in MODES}))

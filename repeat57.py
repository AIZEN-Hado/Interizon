from conflict55 import *

def trial(repeat,judge=decide,cls=Store):
    d=Counter()
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'db'
        db=cls(path,'provisional')
        probes=[]
        for i,s in enumerate(TRUE+SUFFIX):
            k='rice'+str(i)
            p=db.add('Ada',1,'a','I hate '+k)
            text='I love '+k+s+(' ('+k+')' if repeat else '')
            q=db.add('Ada',2,'b',text)
            probes.append((k,q,q if i<len(TRUE) else p,text.index(k)))
        db.db.close()
        db=cls(path,'provisional')
        for k,q,g,start in probes:
            rows=db.evidence('Ada',k,2,q)
            if rows[0]['ingestion']==q:d['correct_offset' if rows[0]['span'][0]==start else 'bad_offset']+=1
            else:d['unparsed']+=1
            status,b,ids=resolve(rows,judge)
            d['correct' if status=='D' and ids==(g,) and b==(1 if g==q else 2) else status]+=1
        db.db.close()
    return dict(d)
if __name__=='__main__':print(json.dumps([trial(False),trial(True)]))

import json,tempfile
from pathlib import Path
from provisional import Store
from collections import Counter
PREFIX=['In her own words, ','My brother muttered, ','The line reads, ',
        'In the play, ','My teammate texted, ','She whispered, ',
        'The fictional narrator declares, ','He replied, ']
REAL=['Honestly, ','Well, ','Actually, ','So, ','Yeah, ','Also, ','Wow, ','But, ']

def bench(mode):
    r=Counter()
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'store'
        db=Store(path,mode)
        probes=[]
        for n,p in enumerate(PREFIX+REAL):
            obj=f'item{n}'
            for a,x,y,b in [('Ada','like','hate',1),('Ben','hate','like',2)]:
                i=db.add(a,1,'A',f'I {x} {obj}')
                j=db.add(a,2,'B',f'{p}I {y} {obj}')
                probes.append((a,obj,j,'report' if n<8 else 'real',(b,i) if n<8 else (3-b,j)))
        db.db.close()
        db=Store(path,mode)
        for a,k,j,kind,g in probes:
            state,b,i=db.read(a,k,2,j)
            r[kind+'_'+state+('_hit' if (b,i)==g else '_miss')]+=1
        db.db.close()
    return dict(r)
if __name__=='__main__':print(json.dumps({m:bench(m) for m in ['immediate','bilateral','provisional','admit']}))

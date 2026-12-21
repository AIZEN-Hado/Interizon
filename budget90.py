import json,tempfile
from collections import Counter
from pathlib import Path
from qualify88 import qualified,indexed
from select87 import candidates
from clarify82 import Clarified

def run():
    out={}
    with tempfile.TemporaryDirectory() as folder:
        for size in (0,4,32,128):
            db=Clarified(Path(folder)/f'log{size}')
            known=db.write('Ben',1,'Maybe I like tea.')
            probes=[]
            for actor in ('Ada','Mira'):
                first=db.write(actor,1,'Maybe I like tea.')
                for i in range(size):
                    db.write(actor,3,f'Maybe I like distractor{i}.')
                older_head=db.write(actor,2,'Maybe I hate olives.')
                repeated=db.write(actor,4,'Maybe I hate tea.')
                probes.extend([(actor,3,repeated,'tea',(first,13)),
                               (actor,4,older_head,'tea',(first,13)),
                               (actor,4,repeated,'tea',None),
                               (actor,4,repeated,'negative tea',(repeated,13)),
                               (actor,4,repeated,f'tea in message #{first}',(first,13)),
                               (actor,4,repeated,f'#{first}@13',(first,13)),
                               (actor,4,repeated,f'#{known}@13',None)])
            db.db.close()
            db=Clarified(Path(folder)/f'log{size}')
            for actor,time,head,query,gold in probes:
                rows=candidates(db,actor,time,head)
                results={'window':qualified(query,rows),
                         'indexed':indexed(db,actor,time,head,query),
                         'oracle_budget':qualified(query,rows,len(rows))}
                for method,item in results.items():
                    got=item.ref if item else None
                    label='correct' if got==gold and gold else 'withheld' if got==gold else 'missed' if not got else 'wrong'
                    out.setdefault(str(size),{}).setdefault(method,Counter())[label]+=1
            db.db.close()
    return out
if __name__=='__main__':print(json.dumps(run()))

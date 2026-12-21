import json
import tempfile
from collections import Counter
from pathlib import Path
from clarify82 import Clarified

SCENARIOS=[
    [],
    [(7,'confirm'),(8,'reject')],
    [(6,'reject'),(9,'confirm')],
    [(9,'reject'),(6,'confirm')],
    [(6,'confirm'),(9,'pending')],
    [(6,'confirm'),(8,'undo')],
    [(7,'confirm'),(9,'drop')],
    [(9,'confirm'),(6,'direct')],
]

def run():
    scores={}
    checks=Counter()
    with tempfile.TemporaryDirectory() as folder:
        for index, actions in enumerate(SCENARIOS):
            path=Path(folder)/str(index)
            db=Clarified(path)
            base=db.write('Ada',1,'I hate tea.')
            rice=db.write('Ada',1,'I hate rice.')
            raw='Maybe I like tea. Maybe I like rice.'
            change=db.write('Ada',4,raw)
            hints={key:raw.index(key) for key in ('tea','rice')}
            db.write('Ben',5,'I like tea.')
            for args in [('Ben',5,change,hints['tea'],'tea',1,'confirm'),
                         ('Ada',5,change,hints['rice'],'tea',1,'confirm'),
                         ('Ada',5,change,hints['tea'],'tea',2,'confirm'),
                         ('Ada',3,change,hints['tea'],'tea',1,'confirm'),
                         ('Ada',5,base,7,'tea',2,'confirm')]:
                try:
                    db.clarify(*args)
                except ValueError:
                    checks['rejected']+=1
                else:
                    raise AssertionError(args)
            records=[]
            revisions=[]
            for time,action in actions:
                if action in ('undo','drop'):
                    ref=revisions[-1] if action=='undo' else change
                    event=db.write('Ada',time,'withdraw',ref)
                elif action=='direct':
                    event=db.write('Ada',time,'I hate tea.')
                else:
                    event=db.clarify('Ada',time,change,hints['tea'],'tea',1,action)
                    revisions.append(event)
                records.append((time,event,action))
            maximum=db.db.execute('select max(id) from journal').fetchone()[0]
            assert maximum==4+len(actions)
            db.db.close()
            db=Clarified(path)
            for known in range(2,maximum+1):
                for time in (1,4,6,7,8,9):
                    visible=sorted(x for x in records if x[0]<=time and x[1]<=known)
                    operations={a:i for _,i,a in visible}
                    decisions=[(i,a) for _,i,a in visible if a in ('confirm','reject','pending')
                               and not (a=='confirm' and 'undo' in operations)]
                    revision,decision=decisions[-1] if decisions else (None,None)
                    for key in hints:
                        old=(base if key=='tea' else rice,7)
                        next_ref=(change,hints[key])
                        direct=key=='tea' and 'direct' in operations
                        withdrawn='drop' in operations
                        available=time>=4 and known>=change and not withdrawn
                        if direct:
                            gold=('D',2,((operations['direct'],7),),())
                        elif not available or (key=='tea' and decision=='reject'):
                            gold=('D',2,(old,),())
                        elif key=='tea' and decision=='confirm':
                            gold=('D',1,(next_ref,),(revision,))
                        else:
                            gold=('C',0,(next_ref,old),(revision,) if key=='tea' and revision else ())
                        for policy in ('linked','immediate','prior','original'):
                            got=db.view('Ada',key,time,known,policy)
                            out=scores.setdefault(policy,Counter())
                            out['provenance']+=got==gold
                            if got[:2]==gold[:2] and got[2]==gold[2]:
                                out['correct']+=1
                            elif got[0] in ('C','P','U'):
                                out['deferred']+=1
                            elif got[1]==2:
                                out['stale_or_premature_prior']+=1
                            else:
                                out['unsupported']+=1
                        if key=='tea':
                            assert db.clarification_history('Ada',change,hints[key],time,known)==decisions
                            checks['history']+=1
            db.db.close()
    assert scores['linked']['correct']==scores['linked']['provenance']
    return dict(scores=scores,checks=checks)
if __name__=='__main__':
    print(json.dumps(run(),indent=2))

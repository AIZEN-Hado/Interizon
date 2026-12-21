import json,tempfile
from collections import Counter
from pathlib import Path
from clarify82 import Clarified
from select87 import candidates,choose,unique,exact,nearest,lexical

def run():
    scores={}
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'journal'
        db=Clarified(path)
        probes=[]
        for index in range(8):
            actor=f'owner{index}'
            other=f'other{index}'
            old=db.write(actor,1,'Maybe I like tea.')
            recent_raw='Maybe I hate tea. Maybe I like rice.'
            recent=db.write(actor,4,recent_raw)
            rival=db.write(other,4,'Maybe I like tea.')
            late=db.write(actor,2,'Maybe I like soup.')
            removed=db.write(actor,6,'undo',old)
            decision=db.clarify(actor,7,recent,13,'tea',2,'reject')
            end=db.write(actor,8,'undo',decision)
            for tag,q,t,n,gold in [
                ('unnamed','I confirm that',5,late,None),
                ('unique','rice',5,late,(recent,31)),
                ('repeated','tea',5,late,None),
                ('explicit',f'#{old}@13',5,late,(old,13)),
                ('wrong actor',f'#{rival}@13',5,late,None),
                ('wrong offset',f'#{recent}@14',5,late,None),
                ('two names','tea and rice',5,late,None),
                ('out of order','soup',5,late,(late,13)),
                ('future effective','soup',1,late,None),
                ('not known','soup',5,recent,None),
                ('withdrawn',f'#{old}@13',6,removed,None),
                ('withdrawal unavailable',f'#{old}@13',5,removed,(old,13)),
                ('decision','tea',7,decision,None),
                ('decision undone','tea',8,end,(recent,13)),
            ]:
                probes.append((tag,q,actor,t,n,gold))
        db.db.close()
        db=Clarified(path)
        for tag,q,actor,t,n,gold in probes:
            rows=candidates(db,actor,t,n)
            for method in [exact,unique,nearest,lexical,choose]:
                pred=method(q,rows)
                ref=pred.ref if pred else None
                key='correct' if gold and ref==gold else 'withheld' if not gold and not ref else 'missed' if not ref else 'wrong'
                scores.setdefault(method.__name__,Counter())[key]+=1
                if method is choose:
                    assert key in ('correct','withheld'),(tag,ref,gold)
        db.db.close()
    return scores
if __name__=='__main__':print(json.dumps(run()))

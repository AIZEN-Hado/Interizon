import json,tempfile
from pathlib import Path
from snapshot84 import submit,watermark,Clarified
from collections import Counter

def test():
    results={}
    with tempfile.TemporaryDirectory() as folder:
        for token in (False,True):
            scores=results[str(token)]=Counter()
            for case in ('reverted','other_span','future','other_actor'):
                path=Path(folder)/f'{token}_{case}'
                db=Clarified(path)
                ref=db.write('Ada',1,'Maybe I like tea. Maybe I like rice.')
                observed=watermark(db,'Ada',5,ref,13)
                if case=='reverted':
                    rel=db.clarify('Ada',4,ref,13,'tea',1,'reject')
                    db.write('Ada',4,'undo',rel)
                elif case=='other_span':
                    db.clarify('Ada',4,ref,31,'rice',1,'reject')
                elif case=='future':
                    db.clarify('Ada',6,ref,13,'tea',1,'reject')
                else:
                    db.write('Ben',4,'Maybe I like tea.')
                try:
                    submit(db,'Ada',5,ref,13,'tea',1,'confirm',None,observed if token else None)
                except ValueError as exc:
                    assert str(exc)=='Selection history changed'
                    scores['rejected_'+case]+=1
                else:
                    scores['accepted_'+case]+=1
                db.db.close()
    return results
if __name__=='__main__':
    print(json.dumps(test()))

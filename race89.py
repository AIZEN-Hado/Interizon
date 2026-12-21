import json,tempfile
from collections import Counter
from pathlib import Path
from bind89 import select,commit
from clarify82 import Clarified

CASES=['collision','finalized','replacement','other_actor','other_key','future','historical_collision']
def run():
    results={}
    with tempfile.TemporaryDirectory() as folder:
        for guarded in (False,True):
            out=results[str(guarded)]=Counter()
            for case in CASES:
                path=Path(folder)/f'{guarded}-{case}'
                db=Clarified(path)
                original=db.write('Ada',1,'Maybe I like tea.')
                chosen=select(db,'Ada',5,'tea')
                assert chosen.ref==(original,13)
                rival=Clarified(path)
                if case in ('collision','replacement','historical_collision'):
                    rival.write('Ada',1 if case=='historical_collision' else 4,'Maybe I hate tea.')
                if case=='replacement':
                    rival.write('Ada',4,'withdraw',original)
                if case=='finalized':
                    rival.clarify('Ada',4,original,13,'tea',1,'reject')
                if case=='other_actor':
                    rival.write('Ben',4,'Maybe I hate tea.')
                if case=='other_key':
                    rival.write('Ada',4,'Maybe I like rice.')
                if case=='future':
                    rival.write('Ada',6,'Maybe I hate tea.')
                rival.db.close()
                try:
                    event=commit(db,chosen,'confirm','Confirm that.','turn:4',recheck=guarded)
                except ValueError:
                    out['rejected_'+case]+=1
                else:
                    out['accepted_'+case]+=1
                    assert db.clarification_history('Ada',original,13,5,event)==[(event,'confirm')]
                db.db.close()
    return results
if __name__=='__main__':print(json.dumps(run()))

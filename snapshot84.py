"""Compare-and-set clarification submitted from a current UI view."""
import json,tempfile
from collections import Counter
from pathlib import Path
from clarify82 import Clarified

def submit(db,actor,time,ref,offset,target,sign,decision,expected,observed=None,*,raw=None,source="clarification",validate_selection=None):
    db.db.execute('BEGIN IMMEDIATE')
    try:
        # Submission checks the current ingestion head at its effective time.
        head=db.db.execute('SELECT max(id) FROM journal').fetchone()[0]
        if validate_selection is not None and not validate_selection(head):
            raise ValueError('Selection changed')
        active=db.db.execute("""SELECT 1 FROM journal j WHERE id=? AND actor=? AND t<=?
            AND NOT EXISTS(SELECT 1 FROM journal w WHERE w.retract=j.id AND w.t<=?)""",
            (ref,actor,time,time)).fetchone()
        if not active:
            raise ValueError('Inactive selection')
        history=db.clarification_history(actor,ref,offset,time,head)
        latest = history[-1][0] if history else None
        if observed is not None and observed!=watermark(db,actor,time,ref,offset):
            raise ValueError('Selection history changed')
        if latest!=expected:
            raise ValueError('Stale revision')
        # The nested connection context in clarify commits the transaction.
        return db.clarify(actor,time,ref,offset,target,sign,decision,raw=raw,source=source)
    finally:
        if db.db.in_transaction:
            db.db.rollback()

def watermark(db,actor,time,ref,offset):
    """Newest effective write related to this exact mention, active or withdrawn."""
    return db.db.execute("""WITH related(id) AS (
        SELECT :ref UNION SELECT event FROM clarification WHERE ref=:ref AND lo=:offset
        )
        SELECT max(j.id) FROM journal j
        WHERE j.actor=:actor AND j.t<=:time
        AND (j.id IN related OR j.retract IN related)
        """,dict(actor=actor,time=time,ref=ref,offset=offset)).fetchone()[0]

def test():
    scores={}
    with tempfile.TemporaryDirectory() as folder:
        for guarded in (False,True):
            out=scores[str(guarded)]=Counter()
            for case in ('same_time','withdraw_mention','withdraw_revision',
                         'matching','future_revision','unrelated'):
                path=Path(folder)/f'{guarded}_{case}'
                db=Clarified(path)
                db.write('Ada',1,'I hate tea.')
                ref=db.write('Ada',2,'Maybe I like tea.')
                offset=13
                rival=Clarified(path)
                expected=None
                if case in ('same_time','matching','withdraw_revision','future_revision'):
                    rev=rival.clarify('Ada',9 if case=='future_revision' else 4,ref,offset,'tea',1,'reject')
                    if case in ('matching','withdraw_revision'):
                        expected=rev
                    if case=='withdraw_revision':
                        rival.write('Ada',4,'undo',rev)
                elif case=='withdraw_mention':
                    rival.write('Ada',4,'undo',ref)
                else:
                    rival.write('Ben',4,'I like tea.')
                rival.db.close()
                try:
                    if guarded:
                        submit(db,'Ada',4,ref,offset,'tea',1,'confirm',expected)
                    else:
                        db.clarify('Ada',4,ref,offset,'tea',1,'confirm')
                except ValueError:
                    out['rejected_'+case]+=1
                else:
                    out['accepted_'+case]+=1
                db.db.close()
    return scores
if __name__=='__main__':
    print(json.dumps(test()))

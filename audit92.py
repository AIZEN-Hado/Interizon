"""Frozen extraction audit on the final cue-selected LoCoMo slice."""
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from bilateral import bilateral
from branch import Ledger
from clarify82 import Clarified
from pref_sample import sample
from audit_parser92 import parsed
from pending81 import cautious

START, STOP = 1160, 1210

def audit(path, gold_file, fixed=False):
    annotations = {int(k):tuple(v) for k,v in json.loads(Path(gold_file).read_text()).items()}
    assert set(annotations) <= set(range(START,STOP))
    data = sample(path,True)
    labels = {i: annotations.get(i) for i in range(START,STOP)}
    result = {name:Counter() for name in ('main','bilateral','experimental')}
    failures = []
    with tempfile.TemporaryDirectory() as folder:
        loc = Path(folder)
        db = Clarified(loc/'experimental')
        if not fixed:
            db.parser = lambda actor, text: cautious(actor, text, parser=parsed)
        base = Ledger(loc/'default')
        for i in labels:
            conv,turn,position,actor,raw = data[i]
            assert db.write(actor,i,raw)==base.write_memory(raw,actor,i,src=f'{conv}/{turn}/{position}')==i-START+1
        db.db.close()
        base.db.close()
        db = Clarified(loc/'experimental')
        if not fixed:
            db.parser = lambda actor, text: cautious(actor, text, parser=parsed)
        base = Ledger(loc/'default')
        for i,expected in labels.items():
            conv,turn,position,actor,raw = data[i]
            event = i-START+1
            assert db.db.execute('select raw,actor,t from journal where id=?',(event,)).fetchone()==(raw,actor,i)
            predictions = {'experimental':set(),'bilateral':set(),'main':set()}
            if event not in base.pending:
                for key,time in base.evidence:
                    if time==i and key[0]=='pref':
                        predictions['main'].add((key[-1],base.evidence[key,time][0][1]))
            direct = bilateral(raw,actor,i)
            if direct:
                predictions['bilateral'].add((direct[0][-1],direct[1]))
            rows=db.db.execute('select lo,hi,target,sign,kind from mention where event=?',(event,)).fetchall()
            for lo,hi,target,sign,kind in rows:
                assert raw[lo:hi].casefold()==target
                if kind=='direct':
                    answer=db.view(actor,target,i,event)
                    if answer[:2]==('D',sign) and (event,lo) in answer[2]:
                        predictions['experimental'].add((target,sign))
                elif kind=='pending':
                    result['experimental']['pending']+=1
            gold={expected} if expected else set()
            for method,pred in predictions.items():
                result[method].update(tp=len(gold & pred),fp=len(pred-gold),fn=len(gold-pred))
                if method=='experimental' and pred!=gold:
                    failures.append(dict(index=i,pred=sorted(pred),gold=expected))
        db.db.close()
        base.db.close()
    return dict(sentences=len(labels),gold=len(annotations),metrics=result,failures=failures)

if __name__=='__main__':
    print(json.dumps(audit(*sys.argv[1:]),indent=2))

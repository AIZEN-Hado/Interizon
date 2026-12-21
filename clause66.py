"""Persist assertion context alongside each known-key mention."""
import json
import re
import tempfile
from collections import Counter
from pathlib import Path

from binding58 import Bound
from conflict55 import fields, resolve
from nested65 import VALID, INVALID
from recover64 import recover
from replay63 import models

DENIAL = re.compile(r'\b(wrong to say|never meant|is false|take that back|scratch that|cancel that|retract)\b', re.I)
REPORT = re.compile(r'\b(says|said|wrote|replied|claimed|took my comment|read out loud)\b', re.I)

def context(text, actor, start):
    prefix = text[:start]
    quote = prefix.count('"') % 2
    names = re.findall(r'\b([A-Z][a-z]+)\s+(?:said|says|wrote|replied|claimed)\b', text)
    if DENIAL.search(text):
        return actor, 'cancel'
    if quote or REPORT.search(text):
        return names[0] if names else '?', 'report'
    if re.search(r'\b(if|unless|imagine)\b|\?',text,re.I):
        return actor, 'pending'
    return actor, 'assert'

def persist(db, classifier):
    db.db.execute("""CREATE TABLE mentions(id INTEGER PRIMARY KEY, origin TEXT,
                     disposition TEXT, FOREIGN KEY(id) REFERENCES journal(id))""")
    with db.db:
        for i,a,s in db.db.execute('select id,actor,raw from journal'):
            match = re.search(r'\bI (?:like|hate|love|dislike)\b', s, re.I)
            if match:
                origin,status = classifier(s,a,match.start())
                db.db.execute('insert into mentions values(?,?,?)',(i,origin,status))

def evaluate(cases, classifier=context):
    word = models()['word50']
    scores = {}
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'journal'
        db = Bound(path,'bilateral')
        probes = []
        for j,(pattern,valid) in enumerate(cases):
            for role,(a,b) in enumerate([('Ada','Ben'),('Ben','Ada')]):
                k = f'fruit{j}x{role}'
                prior,verb,sign = ('hate','like',2) if role else ('like','hate',1)
                first = db.add(a,1,'a',f'I {prior} {k}')
                text = pattern.format(actor=a,other=b,verb=verb,target=k)
                claim = db.add(a,5,'b',text)
                alternate = db.add(b,6,'c',f'I {verb} {k}')
                late = db.add(a,3,'d',f'I {prior} {k}')
                revoke = db.add(a,7,'e','withdraw',claim)
                for stage,when,known,expected in [('online',5,claim,first),('late',6,revoke,late),
                                                  ('past',4,revoke,late),('withdraw',7,revoke,late),
                                                  ('other',6,revoke,alternate)]:
                    change = valid and stage in ('online','late')
                    gold = (claim,3-sign) if change else (expected,3-sign if stage=='other' else sign)
                    probes.append((stage,b if stage=='other' else a,k,when,known,gold,change,j))
        persist(db,classifier)
        db.db.close()
        db = Bound(path,'bilateral')
        statuses = dict(db.db.execute('select id,disposition from mentions'))
        for stage,a,k,t,n,gold,change,j in probes:
            state,sign,i = db.read(a,k,t,n)
            answers = {'bilateral':(state,sign,(i,))}
            rows = recover(db,a,k,t,n,db.evidence(a,k,t,n))
            def judge(e):
                return {'assert':True,'cancel':False,'report':False,'pending':None}[statuses[e['ingestion']]]
            answers['clause'] = resolve(rows,judge)
            answers['unbound'] = resolve(rows,lambda e: True)
            answers['word'] = resolve(rows,lambda e: word(*fields(e)))
            answers['no_cancel'] = resolve(rows,lambda e: True if statuses[e['ingestion']]=='cancel' else judge(e))
            answers['no_report'] = resolve(rows,lambda e: True if statuses[e['ingestion']]=='report' else judge(e))
            for name,(status,pol,ids) in answers.items():
                if status=='C':
                    assert len(set(ids))==2 and gold[0] in ids
                result = 'hit' if status=='D' and (ids[0],pol)==gold else ('wrong' if status=='D' else status)
                label = ('new_' if change else 'old_') + result
                scores.setdefault(stage,{}).setdefault(name,Counter())[label]+=1
                if stage=='late' and name=='clause' and result!='hit':
                    scores.setdefault('failures',Counter())[str(j)]+=1
        db.db.close()
    return scores

DEV = [(s,True) for s in VALID]+[(s,False) for s in INVALID]
if __name__=='__main__':
    print(json.dumps(evaluate(DEV),indent=2))

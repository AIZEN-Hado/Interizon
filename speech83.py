import json
import re
import tempfile
from collections import Counter
from pathlib import Path
from clarify82 import Clarified

GRAMMAR={
    'confirm':re.compile(r'(?:yes[, ]+)?(?:i confirm|confirm)(?: that| it| this statement)?[.!]?',re.I),
    'reject':re.compile(r'(?:no[, ]+)?(?:i reject|reject|scratch)(?: that| it| this statement)?[.!]?',re.I),
    'pending':re.compile(r'(?:mark (?:it|that) pending|i am still unsure)[.!]?',re.I),
}

def exact(text):
    return next((d for d,p in GRAMMAR.items() if p.fullmatch(text.strip())),None)

def keyword(text):
    return next((decision for cue,decision in [('confirm','confirm'),('reject','reject'),
        ('scratch','reject'),('pending','pending'),('unsure','pending')] if cue in text.lower()),None)

CASES=[
    ('Yes, I confirm that.','confirm'),('Confirm this statement!','confirm'),
    ('Count that as settled.','confirm'),('I stand by it.','confirm'),
    ('No, I reject it.','reject'),('Scratch that.','reject'),
    ('That earlier claim was wrong.','reject'),('I take back what I said.','reject'),
    ('Mark it pending.','pending'),('I am still unsure.','pending'),
    ('I have not made up my mind.','pending'),('Let me think it over.','pending'),
    ('Do not confirm that.',None),('Please ask her to reject it.',None),
    ('“Confirm that,” she said.',None),('If I confirm it, I will tell you.',None),
    ('I reject this menu, which is unrelated.',None),('I am unsure whether she said that.',None),
    ('I can confirm it tomorrow.',None),('Confirm that one and reject the other.',None),
]
def evaluate(cases=CASES,methods=(exact,keyword)):
    scores={}
    with tempfile.TemporaryDirectory() as folder:
        for number,fn in enumerate(methods):
            out=scores[fn.__name__]=Counter()
            path=Path(folder)/str(number)
            db=Clarified(path)
            probes=[]
            for j,(text,gold) in enumerate(cases):
                for actor,prior,verb,sign in [('Ada','hate','like',1),('Ben','like','hate',2)]:
                    key=f'tea{j}{actor.lower()}'
                    base=db.write(actor,1,f'I {prior} {key}')
                    raw=f'Maybe I {verb} {key}. Maybe I {verb} rice.'
                    event=db.write(actor,2,raw)
                    offset=raw.index(key)
                    decision=fn(text)
                    revision=db.clarify(actor,3,event,offset,key,sign,decision) if decision else None
                    known=revision or event
                    probes.append((actor,key,event,offset,base,known,sign,gold,decision,revision))
                    out['exact' if decision==gold else 'missed' if decision is None else 'false']+=1
            db.db.close()
            db=Clarified(path)
            for actor,key,event,offset,base,known,sign,gold,decision,revision in probes:
                actual=db.view(actor,key,3,known)
                expected={'confirm':('D',sign,((event,offset),),(revision,)),
                          'reject':('D',3-sign,((base,7),),())}
                assert actual==expected.get(decision,('C',0,((event,offset),(base,7)),(revision,) if revision else ()))
                rice=db.view(actor,'rice',3,known)
                assert rice[0]=='P' and rice[2][0][0]==event
                out['replay']+=1
            db.db.close()
    return scores
if __name__=='__main__':
    print(json.dumps(evaluate()))

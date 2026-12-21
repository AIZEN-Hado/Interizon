"""Multiple known-key mentions per journal row, with source audit."""
import json,re,tempfile
from collections import Counter
from pathlib import Path
from binding58 import Bound
from medium77 import media

MENTION=re.compile(r"\bI (like|hate) (\w+)",re.I)
QUOTED=re.compile(r'"[^"]*"')
CANCEL=re.compile(r'^\s*[.!?;]\s*(?:scratch that|I take that back)\b',re.I)

def extract(actor,raw):
    text=raw.replace('“','"').replace('”','"')
    quotes=list(QUOTED.finditer(text))
    for match in MENTION.finditer(text):
        lo,hi=match.span(2)
        quote=next((q for q in quotes if q.start()<lo<q.end()),None)
        source=actor
        kind='direct'
        if quote:
            tail=re.split(r'[.!?;]',text[quote.end():])[0]
            source=media(tail,True)
            kind='quote'
        else:
            before=re.split(r'[.!?;]',text[:match.start()])[-1].strip().lower()
            if before.endswith(('maybe','perhaps','suppose')):
                kind='pending'
            if CANCEL.match(text[hi:]):
                kind='cancel'
        yield lo,hi,match[2].lower(),1 if match[1].lower()=='like' else 2,kind,source

class Journal(Bound):
    def __init__(self,path,parser=extract):
        super().__init__(path,'provisional')
        self.db.execute("""CREATE TABLE IF NOT EXISTS mention(
             event INTEGER, lo INTEGER, hi INTEGER, target TEXT, sign INTEGER,
             kind TEXT, origin TEXT, PRIMARY KEY(event,lo))""")
        self.db.execute('CREATE INDEX IF NOT EXISTS target_lookup ON mention(target,event)')
        self.parser=parser

    def write(self,actor,t,text,withdraw=None):
        with self.db:
            if withdraw is not None and not self.db.execute(
                'SELECT id FROM journal WHERE actor=? AND id=? AND retract IS NULL',
                (actor,withdraw)).fetchone():
                raise ValueError('Invalid withdrawal')
            event=self.db.execute("""INSERT INTO journal(actor,t,raw,src,retract)
                VALUES(?,?,?,'chat',?)""",(actor,t,text,withdraw)).lastrowid
            if withdraw is None:
                self.db.executemany('INSERT INTO mention VALUES(?,?,?,?,?,?,?)',
                                    [(event,*row) for row in self.parser(actor,text)])
        return event

    def current(self,actor,target,t,known,policy):
        rows=self.db.execute("""SELECT j.id,m.lo,m.sign,m.kind,m.origin
             FROM mention m JOIN journal j ON j.id=m.event
             WHERE j.actor=? AND m.target=? AND j.t<=? AND j.id<=?
             AND NOT EXISTS (SELECT 1 FROM journal w WHERE w.retract=j.id AND w.t<=? AND w.id<=?)
             ORDER BY j.t DESC,j.id DESC,m.lo DESC""",(actor,target,t,known,t,known))
        pending=[]
        for event,lo,sign,kind,source in rows:
            ref=(event,lo)
            if kind=='cancel':
                continue
            if kind=='quote' and (policy=='isolated' or (policy=='attributed' and source!=actor)):
                continue
            if kind=='pending':
                pending.append((ref,sign))
                continue
            for other,b in pending:
                if b!=sign:
                    return 'C',0,(other,ref)
            return 'D',sign,(ref,)
        if pending:
            for other,b in pending[1:]:
                if b!=pending[0][1]:
                    return 'C',0,(pending[0][0],other)
            return 'P',pending[0][1],(pending[0][0],)
        return 'U',0,()

CASES=[
    ('I like {k}. “I hate {k},” {a} declared on the radio.', 'new'),
    ('“I hate {k},” {b} stated from the stage. I like {k}.','new'),
    ('“I like {k},” {b} copied from the sign.', 'old'),
    ('“I like {k},” {a} remarked on the phone.', 'old'),
    ('I like {k}. Scratch that. “I like {k},” {b} replied.', 'old'),
    ('Maybe I like {k}. “I hate {k},” {a} insisted on the radio.', 'conflict'),
]
def test(cases=CASES,parser=extract):
    scores={}
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'journal'
        db=Journal(path,parser)
        probes=[]
        for j,(template,label) in enumerate(cases):
            for a,b in [('Mira','Noel'),('Noel','Mira')]:
                k=f'item{j}{a.lower()}'
                first=db.write(a,1,'I hate '+k)
                msg=template.format(k=k,a=a,b=b)
                claim=db.write(a,5,msg)
                opposite=db.write(b,6,'I like '+k)
                late=db.write(a,3,'I hate '+k)
                end=db.write(a,7,'withdraw',claim)
                pos=msg.rfind(k) if label=='new' and msg.startswith('“') else msg.index(k)
                for stage,actor,time,n,prior in [('live',a,5,claim,first),('late',a,6,end,late),
                         ('past',a,4,end,late),('withdrawn',a,7,end,late),('other',b,6,end,opposite)]:
                    truth=('D',2,((prior,7),))
                    if actor==b:
                        truth=('D',1,((prior,7),))
                    elif stage in ('live','late'):
                        if label=='new':truth=('D',1,((claim,pos),))
                        if label=='conflict':truth=('C',0,((claim,pos),(prior,7)))
                    probes.append((stage,actor,k,time,n,truth,label))
        db.db.close()
        db=Journal(path,parser)
        for stage,a,k,t,n,gold,label in probes:
            for policy in ['flat','attributed','isolated']:
                got=db.current(a,k,t,n,policy)
                tag=label if stage in ('live','late') else stage
                scores.setdefault(stage,{}).setdefault(policy,Counter())[tag+('_hit' if got==gold else ('_deferred' if got[0] in ('C','P') else '_miss'))]+=1
        db.db.close()
    return scores
if __name__=='__main__':print(json.dumps(test()))

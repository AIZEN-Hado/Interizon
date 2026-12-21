import json,re,tempfile
from pathlib import Path
from collections import Counter
from clause66 import persist,Bound
from subject70 import subject,VERB,QUOTES70
from origin69 import QUOTES

ACTION = r'(?:'+VERB+r'|[a-z]+ed)'
PRE = re.compile(r'\b([A-Z][a-z]+|I)\s+'+ACTION+r'\b')
POST = re.compile(r'^\s*[,—-]?\s*'+ACTION+r'\s+([A-Z][a-z]+|I)\b')

def preferred(text,actor,start):
    s=text.replace('“','"').replace('”','"')
    if s[:start].count('"')%2==0:
        return subject(text,actor,start)
    left=s.rfind('"',0,start)
    right=s.find('"',start)
    before=re.split(r'[.!?;]',s[:left])[-1]
    after=re.split(r'[.!?;]',s[right+1:])[0] if right>=0 else ''
    names=PRE.findall(before)+PRE.findall(after)
    if not names:
        names=POST.findall(after)
    sources={actor if n=='I' else n for n in names}
    return (next(iter(sources)) if len(sources)==1 else '?'),'report'

NEW=[
    '{other} informed {actor}, “I like tea.”',
    '“I like tea,” {other} reminded {actor}.',
    '“I like tea,” murmured {other}.',
    '{other} confessed to {actor}, “I like tea.”',
    '“I like tea,” responded {other} to {actor}.',
    '{other} insisted, “I like tea.”',
]
UNKNOWN=[
    '{other} listened while a stranger said, “I like tea.”',
    '{other} smiled as someone whispered, “I like tea.”',
    '“I like tea,” someone told {other}.',
    'A message addressed to {other} read, “I like tea.”',
]
def measure(fn,patterns,unknown=False):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'messages'
        db=Bound(path,'bilateral')
        gold={}
        for template in patterns:
            for a,b in [('Mira','Noel'),('Noel','Mira')]:
                s=template.format(actor=a,other=b,verb='like',target='tea')
                gold[db.add(a,1,'chat',s)]=('?' if unknown else b)
        persist(db,fn)
        db.db.close()
        db=Bound(path,'bilateral')
        out=Counter()
        for i,name,status in db.db.execute('select * from mentions'):
            out['hit' if name==gold[i] and status=='report' else 'wrong']+=1
        db.db.close()
        assert sum(out.values())==len(gold)
        return out
if __name__=='__main__':
    print(json.dumps({f.__name__:[measure(f,p) for p in [QUOTES,QUOTES70,NEW]]+
                      [measure(f,UNKNOWN,True)] for f in [subject,preferred]}))

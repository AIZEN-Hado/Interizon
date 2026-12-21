"""Known quote boundary, inferred attribution. Hold out complete verb pairs."""
import json
import re
from collections import Counter
from dataclasses import dataclass
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from region74 import scoped

PAIRS = [('remarked','copied'),('responded','noticed'),('murmured','spotted'),
         ('announced','discovered'),('explained','observed'),('declared','transcribed'),
         ('whispered','deciphered'),('insisted','reproduced')]

@dataclass(frozen=True)
class Relation:
    subject: str
    verb: str
    complement: str

def parse(tail):
    tokens = re.findall(r"[A-Za-z]+", tail)
    if len(tokens)<2:
        return Relation('?', '', 'absent')
    subject, verb, *rest = tokens
    if subject.islower():
        subject,verb = verb,subject
    if not subject.istitle() or subject in {'Someone','Somebody','They','A','The'}:
        subject='?'
    head = rest[0] if rest else ''
    kind = {'to':'recipient','from':'source','on':'surface','off':'source',
            'as':'adjunct','while':'adjunct','when':'adjunct'}.get(head,'other')
    return Relation(subject,verb,kind)

def fit(rows,typed):
    def encode(r):
        features={'verb='+r.verb:1}
        if typed:
            features['kind='+r.complement]=1
        return features
    vec=DictVectorizer()
    model=LogisticRegression(C=4,solver='liblinear',random_state=75)
    model.fit(vec.fit_transform([encode(r) for r,y in rows]),[y for r,y in rows])
    def infer(r):
        prob=model.predict_proba(vec.transform([encode(r)]))[0,1]
        return r.subject if prob>=.6 else '?'
    return infer

def examples(pair):
    say,read=pair
    for who,other in [('Mira','Noel'),('Noel','Mira'),('Priya','Mira')]:
        for tail in [f'{who} {say} to {other}',f'{say} {who} as the bus stopped',
                     f'{who} {say} while walking']:
            yield tail,who
        for tail in [f'{who} {read} from a sign',f'{who} {read} on the board',
                     f'{who} {read} off the label']:
            yield tail,'?'

def score(result,method,tail,gold,pred):
    label=('named' if gold!='?' else 'unknown')+('_hit' if gold==pred else '_miss')
    result.setdefault(method,Counter())[label]+=1

def study(groups):
    out={}
    for i,tests in enumerate(groups):
        train=[(parse(t),g!='?') for j,p in enumerate(PAIRS) if j!=i for t,g in examples(p)]
        typed=fit(train,True)
        lexical=fit(train,False)
        for tail,gold in tests:
            r=parse(tail)
            text='“I like tea,” '+tail+'.'
            answers={'typed':typed(r),'verb':lexical(r),'abstain':'?',
                     '74':scoped(text,'Mira',1)[0],
                     'simple': '?' if r.complement in ('source','surface') else r.subject}
            for name,pred in answers.items():
                score(out,name,tail,gold,pred)
    return out
if __name__=='__main__':
    print(json.dumps(study([list(examples(p)) for p in PAIRS])))

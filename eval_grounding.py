"""Synthetic construction transfer, 20 predicates x 10 families x 5 pairs."""
import json, random
from collections import Counter
from grounding import Grounder

# Base, past, withheld near-synonym. Equivalence is a fixture convention.
VERBS = """help helped assisted
call called phoned
visit visited dropped-in-on
thank thanked expressed-gratitude-to
praise praised commended
criticize criticized faulted
invite invited asked-over
warn warned cautioned
question questioned interrogated
hire hired recruited
fire fired dismissed
pay paid compensated
follow followed trailed
protect protected guarded
blame blamed held-responsible-for
support supported backed
greet greeted welcomed
notify notified informed
train trained coached
trust trusted had-faith-in"""
NAMES = "ada ben cleo dana eva finn gia hugo iris jules kai lina mo nero opal pia quin rui sara teo".split()
ROWS = [s.split() for s in VERBS.splitlines()]
TEST = [
    ("time","At noon, {a} {v} {b}.",True),
    ("emphasis","It was {a} who {v} {b}.",True),
    ("passive","Yesterday {b} was quietly {v} by {a}.",True),
    ("negative","{a} did not actually {base} {b}.",False),
    ("never","{b} was never {v} by {a}.",False),
    ("perfect","{a} has recently {v} {b}.",True),
    ("topic","As for {b}, {a} {v} them.",True),
    ("synonym","{a} {alt} {b}.",True),
    ("typo","{a} {broken} {b}.",True),
    ("relative","{b} is the person whom {a} {v}.",True),
]

def dataset(seed=71):
    rng=random.Random(seed)
    for base,v,alt in ROWS:
        for family,pattern,sign in TEST:
            for k in range(5):
                a,b=rng.sample(NAMES,2)
                i=rng.randrange(1,len(v)-1)
                broken=v[:i]+"z"+v[i+1:]
                text=pattern.format(a=a,b=b,v=v,base=base,alt=alt.replace("-"," "),broken=broken)
                yield family,text,(base,a,b,sign)

def train():
    return Grounder([(w,base) for base,v,_ in ROWS for w in (v,base)],NAMES)

def evaluate(parser,examples):
    counts=Counter()
    families=Counter()
    for family,text,gold in examples:
        pred=parser(text)
        counts["total"]+=1
        families[family]+=int(pred==gold)
        if pred is None: counts["abstain"]+=1
        else:
            counts["exact"]+=int(pred==gold)
            counts["bad_polarity"]+=int(pred[-1]!=gold[-1])
            counts["swapped"]+=int(pred[1:3]==gold[2:0:-1])
            counts["wrong_predicate"]+=int(pred[0]!=gold[0])
    return dict(counts=counts,correct_by_family=families)

if __name__=="__main__":
    g=train()
    print(json.dumps({name:evaluate(fn,dataset()) for name,fn in [
        ("exact",lambda t:g.parse(t,False)),("trigram",g.parse)]},indent=2))

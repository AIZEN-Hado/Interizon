"""Additional phrasing probe. Synthetic, authored after pilot, frozen before running."""
from learned import Roles,ROWS,NAMES,evaluate
import json,random

def probe():
    rng=random.Random(103)
    for base,v,alt in ROWS:
        for family,pattern,sign in [
            ("cleft","It was {b} that {a} {v}.",True),
            ("passive_get","{b} got {v} by {a} today.",True),
            ("fronted","{b} was the one {a} did not {base}.",False),
            ("negative_contraction","{a} didn't {base} {b}.",False),
            ("adverb","Without hesitation, {a} promptly {v} {b}.",True)]:
            for _ in range(10):
                a,b=rng.sample(NAMES,2)
                yield family,pattern.format(a=a,b=b,v=v,base=base), (base,a,b,sign)
if __name__=="__main__":
    print(json.dumps(evaluate(Roles(False).parse,probe()),indent=2))

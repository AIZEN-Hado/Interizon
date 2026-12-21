import json,sys
from collections import defaultdict,Counter
def report(path):
    groups=defaultdict(list)
    with open(path) as f:
        for r in map(json.loads,f):groups[r["kind"],r["mode"]].append(r)
    for key,g in groups.items():
        print(*key,*(sum(r[k] for r in g) for k in ('tasks','solved','attempts','optimal','endpoint')),Counter(r['chosen'] for r in g))
if __name__=='__main__': report(sys.argv[1])

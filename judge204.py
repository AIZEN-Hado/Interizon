"""Draw the blind reading sample: half labelled dead, order hidden from the judge.

judge204.py TEST_DIR OUT_TEXT OUT_KEY   the key is not opened until all verdicts are saved
"""
import difflib,json,random,sys
from decay204 import CAP
from engine204 import rows
from mine204 import SPLIT

def sample(folder,n=120,seed=20402):
    pool={True:[],False:[]}
    for repo in SPLIT['test']:
        for i,r in enumerate(rows(folder,repo,CAP)):
            if r['same'] or r['a']==r['b']:
                continue
            for j,item in enumerate(r['items']):
                if item[0]!='fact':
                    pool[not item[-1]].append((repo,i,j,r,item))
    rng=random.Random(seed)
    picked=[(k,)+x for k in (True,False) for x in rng.sample(pool[k],n//2)]
    rng.shuffle(picked)
    return picked

if __name__=='__main__':
    picked=sample(sys.argv[1])
    with open(sys.argv[2],'w') as f:
        for k,(_,repo,i,j,r,item) in enumerate(picked):
            d=list(difflib.unified_diff(r['old'].splitlines(),r['new'].splitlines(),lineterm='',n=4))[2:]
            print(f"### {k} {repo}\nSTATEMENT: {' '.join(item[2].split())}\n"+'\n'.join(x[:150] for x in d[:60])+('\n... cut' if len(d)>60 else ''),file=f)
    json.dump([dict(k=k,dead=p[0],repo=p[1],row=p[2],item=p[3]) for k,p in enumerate(picked)],open(sys.argv[3],'w'))

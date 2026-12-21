import json,statistics as st
from stream import CASES,POLICIES
def report(file):
    with open(file) as f: rows=list(map(json.loads,f))
    print("case",*POLICIES)
    for case in CASES:
        print(case,*(int(st.median(r["size"] for r in rows if r["case"]==case and r["policy"]==p)) for p in POLICIES))
    for p in POLICIES:
        times=[s["ms"] for r in rows if r["policy"]==p for s in r["stats"]]
        fits=[sum(s['fit'] for s in r['stats']) for r in rows if r['policy']==p]
        print(p,round(st.mean(times),2),"ms/frame",round(st.mean(fits),2),"fits/stream")
    for r in rows:
        if r['policy']=='hybrid' and r['seed']==101:
            print(r['case'],[(i,s['version'],s['groups']) for i,s in enumerate(r['stats']) if s['fit']])
if __name__=="__main__": report('hybrid.jsonl')

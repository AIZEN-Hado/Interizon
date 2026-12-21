import json,statistics,sys
def report(path):
    with open(path) as f: data=list(map(json.loads,f))
    print("case policy runs count_ratio ARI precision recall held global nearest hard mixture")
    for case,policy in sorted({(r["case"],r["policy"]) for r in data}):
        rows=[r for r in data if (r["case"],r["policy"])==(case,policy)]
        def total(k):return sum(r[k] for r in rows)
        print(case,policy,len(rows),*[round(v,4) for v in
            [total("discovered")/total('k'),statistics.mean(r['ari'] for r in rows),
             total('tp')/(total('tp')+total('fp')),total('tp')/(total('tp')+total('fn')),
             total('held'),*(total(k)/total('held') for k in ('global','nearest','hard','mixture'))]])
if __name__=='__main__':report(sys.argv[1])

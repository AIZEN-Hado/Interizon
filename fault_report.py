from fault_planning import compare,json
from collections import Counter
def report(rows):
    assert len(rows)==320
    assert len(set((r['seed'],r['kind'],r['method']) for r in rows))==320
    compare(rows,[('low','raw'),('low','filter'),('consensus','raw'),('consensus','filter')])
    for kind in ('clean','single','double','burst'):
        for m in ('low','consensus'):
            sub=[r for r in rows if r['kind']==kind and r['method']==m]
            print(kind,m, {k:sum(r[k] for r in sub) for k in ('fixed','harm','wrong','corrupt')})
if __name__=='__main__':
    with open('fault_planning.jsonl') as f:report(list(map(json.loads,f)))

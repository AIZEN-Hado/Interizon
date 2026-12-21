from noisy import compare,json
for name,n,methods in [
    ('noisy',20,[('guided','balanced')]),
    ('reconcile',20,[('fixed','raw'),('fixed','control'),('discount','fixed')]),
    ('path_repair',20,[('path','raw'),('path','global'),('path','balanced')]),
    ('shared_check',20,[('expanded','raw')]),
    ('strict_check',30,[('expanded','raw'),('strict','raw'),('strict','expanded')])]:
    with open(name+'.jsonl') as f:rows=list(map(json.loads,f))
    print(name)
    for m in set(r['method'] for r in rows):
        for k in set(r['kind'] for r in rows):
            subset=[r for r in rows if r['kind']==k and r['method']==m]
            assert len(subset)==len(set(r['seed'] for r in subset))==n
            if 'harm' in subset[0]:
                print(k,m,'fixed/harm',sum(r['fixed'] for r in subset),sum(r['harm'] for r in subset))
    compare(rows,methods)

from lag import trial,json,np
def compare(path):
    rows=[json.loads(l) for l in open(path)]
    for a,b in [('queue','independent'),('history','queue')]:
        def extract(m):return {r['seed']:r['endpoint'] for r in rows if r['mode']==m}
        x,y=extract(a),extract(b)
        assert x.keys()==y.keys()
        d=np.array([v-y[s] for s,v in x.items()])*100/64
        boot=np.random.default_rng(717).choice(d,(10000,len(d))).mean(axis=1)
        print(a,b,np.round([d.mean(),*np.quantile(boot,[.025,.975])],3))
if __name__=='__main__':
    for seed in range(7301,7401):
        for row in trial(seed,32,.2):print(json.dumps(row))

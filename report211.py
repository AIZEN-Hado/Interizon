"""Summary of experiment 211. report211.py SCORES.jsonl"""
import json,sys
import numpy as np
LOST=('constraint','known failure avoided','decision or fact used');NAMES=dict(a='no notes',b='plain summary',c='our memory',d='whole log')
def interval(x,seed=21101):
    x=np.asarray(x,float);r=np.random.default_rng(seed);b=[x[r.integers(0,len(x),len(x))].mean() for _ in range(5000)]
    return [round(float(v),3) for v in (x.mean(),*np.quantile(b,(.025,.975)))]
def main(path):
    R=[json.loads(l) for l in open(path)];tasks=sorted({r['task'] for r in R});G={(r['task'],r['condition']):r for r in R}
    share=lambda r,cs:sum(r['categories'][c]['passed'] for c in cs)/sum(r['categories'][c]['of'] for c in cs)
    L={c:[share(G[t,c],LOST) for t in tasks] for c in NAMES};F={c:[share(G[t,c],('function',)) for t in tasks] for c in NAMES}
    out=dict(tasks=tasks,lost_knowledge={NAMES[c]:interval(v) for c,v in L.items()},function={NAMES[c]:interval(v) for c,v in F.items()},
        by_category={k:{NAMES[c]:f"{sum(G[t,c]['categories'][k]['passed'] for t in tasks)}/{sum(G[t,c]['categories'][k]['of'] for t in tasks)}" for c in NAMES} for k in ('function',)+LOST},
        jobs_fully_right={NAMES[c]:sum(G[t,c]['complete'] for t in tasks) for c in NAMES},
        memory_minus={NAMES[c]:interval(np.subtract(L['c'],L[c])) for c in 'abd'},by_task={t:{NAMES[c]:round(L[c][i],3) for c in NAMES} for i,t in enumerate(tasks)},
        not_passed={f'{t} {NAMES[c]}':G[t,c]['not_passed'] for t in tasks for c in NAMES if G[t,c]['not_passed']})
    return out
if __name__=='__main__': print(json.dumps(main(sys.argv[1]),indent=1))

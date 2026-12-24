"""Experiment 207: a reader with a multi-tier code memory lives through a library's releases.

agent207.py LIFE_DIR LIB,LIB,... > result.json

After each release it has SESSIONS tasks. Each needs 20 remembered answers; it may recheck a few,
then uses all of them. A mistake is using an answer the current release no longer gives.
Every rule spends exactly the same number of rechecks on exactly the same tasks.
"""
import gzip,json,sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from blame206 import FEATURES,changes,ties
from code_memory import CodeMemory,rare_edits
from vouch206 import survive

SESSIONS,SIZE,SEEDS,LEAST=10,20,10,40
CHECKS=(1,2,4)
MODEL=json.loads((Path(__file__).with_name('model206.json')).read_text())

class Life:
    def __init__(self,folder):
        folder=Path(folder);meta=json.loads((folder/'steps.json').read_text());self.name=meta['name'];self.steps=meta['steps']
        self.state=[json.load(gzip.open(folder/f"{s['version']}.state.gz",'rt')) for s in self.steps];self.edits={};self.tied={}
    def between(self,a,b):
        if (a,b) not in self.edits:
            files={f for m in self.state[a].values() for f in m['lines']}
            self.edits[a,b]=changes(self.steps[a]['site'],self.steps[b]['site'],{f for f in files if (Path(self.steps[a]['site'])/f).exists()})
        return self.edits[a,b]
    def link(self,now):
        def go(release,traces):
            edits=self.between(release,now);out={}
            for k,t in traces.items():
                if (k,release,now) not in self.tied:
                    self.tied[k,release,now]=ties([dict(lines=json.loads(t))],edits)[0]
                out[k]=self.tied[k,release,now]
            return out
        return go

def rules(life,now,rng):
    """Each takes the same evidence and returns doubt. now is a one-item list holding the current release."""
    def edited_lines(t,members,total,release):
        return {k:float(any(kind==0 for _,kind in t[k])) for k in members}
    def oldest(t,members,total,release):
        return {k:float(now[0]-release) for k in members}
    def edited_then_oldest(t,members,total,release):
        return {k:float(any(kind==0 for _,kind in t[k]))*(100+now[0]-release) for k in members}
    def most_edits(t,members,total,release):
        return {k:float(sum(kind==0 for _,kind in t[k])) for k in members}
    def chance(t,members,total,release):
        return {k:float(rng.random()) for k in members}
    def learned(t,members,total,release):
        edits=life.between(release,now[0]);hits=np.zeros(len(edits));M,H,X=[],[],[];n=len(members)
        for k in members:
            for h,kind in t[k]: hits[h]+=kind==0
        for i,k in enumerate(members):
            size=np.log1p(sum(len(v) for v in life.state[release][k]['lines'].values()))/8
            for h,kind in t[k]:
                d=edits[h]['x'];M.append(i);X.append([kind==0,kind==1,kind==2]+[d[z] for z in FEATURES[3:14]]+[hits[h]/n,1/(1+hits[h]*total/n),size])
        if not M: return {k:0. for k in members}
        s,_=survive(dict(M=np.array(M),n=n),np.array(X,float)@np.array(MODEL['w'])+MODEL['b'],MODEL['leak'])
        return dict(zip(members,(-np.expm1(s)).tolist()))
    return dict(chance=chance,oldest=oldest,edited_lines=edited_lines,edited_then_oldest=edited_then_oldest,most_edits=most_edits,rare_edits=rare_edits,learned=learned)

def live(life,name,checks,seed):
    """Returns per release: uses, mistakes, rechecks, rechecks that found a changed answer."""
    task=np.random.default_rng([seed,1]);noise=np.random.default_rng([seed,2]);now=[0]
    rule=rare_edits if name in ('rare_edits','never') else rules(life,now,noise)[name]
    memory=CodeMemory(rule=rule);rank={};alive=set();log=[]
    for t,state in enumerate(life.state):
        now[0]=t
        if t:
            gone={k for k in alive if state[k]['gone']};memory.retire(sorted(gone));alive-=gone
            memory.upgrade(life.link(t))
            pool=sorted(k for k in alive if state[k]['stable'] and state[k]['answer'] is not None)
            if len(pool)>=LEAST:
                w=np.array([1/(5+rank[k]) for k in pool]);w/=w.sum();uses=wrong=spent=useful=0
                for _ in range(SESSIONS):
                    need=[pool[i] for i in task.choice(len(pool),SIZE,replace=False,p=w)]
                    found,first=memory.session(need,0 if name=='never' else checks)
                    for k in first:
                        kind=memory.observe(k,state[k]['answer'],t,state[k]['lines']);spent+=1;useful+=kind=='changed'
                    wrong+=sum(found[k]['answer']!=state[k]['answer'] for k in need if k not in first);uses+=SIZE
                log.append((t,uses,wrong,spent,useful))
        for k in sorted(state):
            if k not in rank and state[k]['good']:
                rank[k]=int(task.integers(0,200));memory.observe(k,state[k]['answer'],t,state[k]['lines']);alive.add(k)
    memory.close()
    return log

def interval(x,seed=20701):
    x=np.asarray(x,float);r=np.random.default_rng(seed)
    b=[x[r.integers(0,len(x),len(x))].mean() for _ in range(5000)]
    return [round(float(v),3) for v in (x.mean(),*np.quantile(b,(.025,.975)))]

NAMES=('never','chance','oldest','edited_lines','edited_then_oldest','most_edits','rare_edits','learned')
def study(folder,libraries,names=NAMES,checks=CHECKS,seeds=SEEDS):
    rate=defaultdict(dict);use=defaultdict(dict);count={}
    for lib in libraries:
        life=Life(Path(folder)/lib)
        base=[live(life,'never',0,s) for s in range(seeds)]
        if not base[0] or not sum(x[2] for b in base for x in b): count[lib]='no use';continue
        count[lib]=dict(releases=len(base[0]),memories=life.steps[-1]['known'],uses=sum(x[1] for b in base for x in b))
        for c in checks:
            for n in names:
                runs=base if n=='never' else [live(life,n,c,s) for s in range(seeds)]
                u,w,k,f=(sum(x[i] for r in runs for x in r) for i in (1,2,3,4))
                rate[c][n]=rate[c].get(n,{})|{lib:100*w/u};use[c][n]=use[c].get(n,{})|{lib:f/k if k else 0}
        print(lib,{n:round(rate[2][n][lib],2) for n in names if 2 in rate},file=sys.stderr,flush=True)
    libs=sorted(l for l in count if count[l]!='no use');out=dict(libraries=count)
    for c in checks:
        A={n:np.array([rate[c][n][l] for l in libs]) for n in names};never=A['never'];avoided={n:1-A[n]/never for n in names}
        out[f'{c} rechecks of {SIZE}']=dict(mistakes_per_100={n:round(float(A[n].mean()),3) for n in names},
            share_of_mistakes_avoided={n:interval(avoided[n]) for n in names if n!='never'},
            rare_edits_minus={n:interval(avoided['rare_edits']-avoided[n]) for n in names if n not in ('never','rare_edits')} if 'rare_edits' in names else {},
            rechecks_that_found_a_change={n:round(float(np.mean([use[c][n][l] for l in libs])),3) for n in names if n!='never'},
            avoided_by_library={l:{n:round(float(avoided[n][i]),3) for n in ('oldest','edited_lines','rare_edits','learned') if n in names} for i,l in enumerate(libs)})
    return out

if __name__=='__main__':
    print(json.dumps(study(sys.argv[1],sys.argv[2].split(',')),indent=1))

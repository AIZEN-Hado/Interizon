"""Learn from a single walk per world. Evaluate unseen start-goal requests."""
import random,json
from collections import Counter,defaultdict,deque

A=range(7)
def dynamics(seed,kind):
    rng=random.Random(seed)
    order=rng.sample(range(6),6)
    def step(s,prev,a):
        delayed=(a if kind=='instant' else prev)
        if delayed==6: return s
        bit=order[delayed]
        change=1<<bit
        if kind=='coupled' and s & (1<<((bit+1)%6)):
            change|=1<<((bit+2)%6)
        if kind=='interaction' and bool(s & (1<<((bit+1)%6))) != bool(s & (1<<((bit+3)%6))):
            change|=1<<((bit+2)%6)
        if kind=="triple" and sum((s>>((bit+j)%6))&1 for j in (1,3,4))%2:
            change|=1<<((bit+2)%6)
        if kind=="majority" and sum((s>>((bit+j)%6))&1 for j in (1,3,4))>=2:
            change|=1<<((bit+2)%6)
        return s^change
    return step

class Model:
    def __init__(self,mode):
        self.mode=mode
        self.counts=defaultdict(Counter)
    def key(self,s,p,a):
        return {'table':(s,p,a),'now':a,'lag':p,'joint':(p,a),
                'state_lag':(s,p)}[self.mode]
    def learn(self,trace):
        for s,p,a,y in trace:
            self.counts[self.key(s,p,a)][s^y]+=1
        self.lookup={k:c.most_common(1)[0][0] for k,c in self.counts.items()}
    def __call__(self,s,p,a):
        d=self.lookup.get(self.key(s,p,a))
        return None if d is None else s^d

def select(trace):
    train=trace[:3*len(trace)//4]
    validation=trace[len(train):]
    results=[]
    for mode in ('now','lag','joint','state_lag','table'):
        m=Model(mode)
        m.learn(train)
        results.append((sum(m(s,p,a)!=y for s,p,a,y in validation),len(m.lookup),mode))
    return min(results)[2]

def plan(fn,start,limit=9):
    frontier=deque([(start,6,())])
    seen={(start,6)}
    paths={start:()}
    while frontier:
        s,p,path=frontier.popleft()
        if len(path)==limit: continue
        for a in A:
            y=fn(s,p,a)
            if y is None or (y,a) in seen: continue
            seen.add((y,a))
            paths.setdefault(y,path+(a,))
            frontier.append((y,a,path+(a,)))
    return paths

def execute(fn,s,path):
    p=6
    for a in path:
        s,p=fn(s,p,a),a
        if s is None: break
    return s

def trial(seed,kind,length=160,follow=False):
    fn=dynamics(seed,kind)
    rng=random.Random(9000+seed)
    s,p=0,6
    trace=[]
    for _ in range(length):
        a=rng.choice(A)
        y=fn(s,p,a)
        trace.append((s,p,a,y))
        s,p=y,a
    chosen=select(trace)
    # Sample reachable targets with shortest paths of at least three actions.
    tasks=[]
    for start in rng.sample(range(64),8):
        paths=plan(fn,start)
        targets=[t for t in paths if len(paths[t])>=3]
        for goal in rng.sample(targets,min(8,len(targets))):
            tasks.append((start,goal,len(paths[goal])))
    # Independent fixed-length trajectory test.
    tests=[(rng.randrange(64),tuple(rng.choices(A,k=8))) for _ in range(100)]
    modes=('now','lag','joint','table','state_lag','selected')
    if follow:
        from conditional import Conditional
        modes=('selected','tree','current_tree','rule','adaptive')
        def fit(m,data):
            obj=Conditional(m) if m in ('rule','tree','current_tree') else Model(m)
            obj.learn(data)
            return obj
        def evaluate(m):
            obj=fit(m,trace[:3*length//4])
            return sum(obj(s,p,a)!=y for s,p,a,y in trace[3*length//4:])
        adaptive=min(('now','lag','rule','current_tree','joint','tree','state_lag','table'),key=evaluate)
    for mode in modes:
        label=chosen if mode=='selected' else mode
        if follow: model=fit(adaptive if mode=='adaptive' else label,trace)
        else:
            model=Model(label)
            model.learn(trace)
        plans={start:plan(model,start) for start in set(t[0] for t in tasks)}
        solved=attempts=optimal=0
        for start,goal,d in tasks:
            path=plans[start].get(goal)
            if path is None: continue
            attempts+=1
            if execute(fn,start,path)==goal:
                solved+=1
                optimal+=int(len(path)==d)
        yield dict(seed=seed,kind=kind,mode=mode,chosen=model.mode,entries=len(model.lookup),
                   tasks=len(tasks),solved=solved,attempts=attempts,optimal=optimal,
                   endpoint=sum(execute(fn,s,path)==execute(model,s,path) for s,path in tests))

if __name__=='__main__':
    for seed in range(1101,1121):
        for kind in ('instant','delayed','coupled'):
            for row in trial(seed,kind): print(json.dumps(row),flush=True)

from collect_walk import walk,evaluate,report,Blocked,random,json
def environment(seed):
    rng=random.Random(seed)
    order=rng.sample(range(6),6)
    rules=[]
    for b in order:
        other=rng.choice([j for j in range(6) if j!=b])
        ix=rng.sample([j for j in range(6) if j not in (b,other)],3)
        rules.append((other,ix,rng.randrange(1,255)))
    def step(s,p,a):
        if p==6:return s
        other,ix,table=rules[p]
        key=sum(((s>>b)&1)<<j for j,b in enumerate(ix))
        return s^(1<<order[p])^(((table>>key)&1)<<other)
    return step
if __name__=='__main__':
    for seed in range(4101,4141):
        f=environment(seed)
        for method in ['balanced','current','guided']:
            row=evaluate(f,walk(f,seed,method),seed,Blocked())
            print(json.dumps(dict(row,kind="arbitrary",method=method)),flush=True)

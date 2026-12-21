"""Compare on a restricted workload with strictly increasing per-key writes."""
import os, random, json, sqlite3, tempfile, time, sys
from collections import Counter, defaultdict
from branch import Ledger, encode_event

def actor(i):
    return f"u{i}"

def preference(a,x,b):
    return f"{a} {['','likes','hates'][b]} x{x}"

def fixture(n):
    m=n//258
    for i in range(m):
        a=actor(i)
        for t in range(4):
            for x in range(64):
                b=1+(i+x+t)%2
                yield preference(a,x,b),a,t,x,b
        for j in (1,3):
            dst=actor((i+j)%m)
            yield f"{a} follows {dst}",a,0,dst,0
    for i in range(n%258):
        yield preference("extra",0,1),"extra",i,0,1

def workload(n,seed,changes):
    m=n//258
    rng=random.Random(seed)
    ops=["now"]*700+["past"]*400+["group"]*400+["write"]*300+["graph"]*200
    rng.shuffle(ops)
    for j,op in enumerate(ops):
        i,x=rng.randrange(m),rng.randrange(64)
        a=actor(i)
        t=4+j
        def value(y):
            return changes.get((i,y),1+(i+y+3)%2)
        if op=="write":
            gold=3-value(x)
            changes[i,x]=gold
        elif op=="past":
            t=rng.randrange(3)
            gold=1+(i+x+t)%2
        elif op=="now":
            gold=value(x)
        elif op=="group":
            count=sum(value(y)==1 for y in range(64))
            gold=(0,count,64-count,0)
        else:
            gold={actor((i+d)%m) for d in (2,4,6)}
        yield op,a,x,t,gold

def run(n,mode,path):
    start=time.perf_counter()
    branch=mode=="branch"
    if branch:
        db=Ledger(path).db
        with db:
            db.executemany("INSERT INTO log(text,actor,t,pol,src) VALUES(?,?,?,NULL,'self')",
                           ((s,a,t) for s,a,t,x,b in fixture(n)))
        db.close()
        ledger=Ledger(path)
        db=ledger.db
    else:
        db=sqlite3.connect(path)
        db.executescript("""
        CREATE TABLE history(a,x,t,b,raw,src DEFAULT 'self',PRIMARY KEY(a,x,t)) WITHOUT ROWID;
        CREATE TABLE current(a,x,b,PRIMARY KEY(a,x)) WITHOUT ROWID;
        CREATE TABLE counts(a PRIMARY KEY,p) WITHOUT ROWID;
        """)
        with db:
            db.executemany("INSERT INTO history(a,x,t,b,raw) VALUES(?,?,?,?,?)",
                           ((a,x,t,b,s) for s,a,t,x,b in fixture(n)))
            db.execute("INSERT INTO current SELECT a,x,b FROM history WHERE b>0 AND (t=3 AND a!='extra' OR a='extra' AND t=(SELECT max(t) FROM history WHERE a='extra'))")
            db.execute("INSERT INTO counts SELECT a,sum(b=1) FROM current GROUP BY a")
        if mode=="python_cache":
            cache=dict(db.execute("SELECT * FROM counts"))
    setup=time.perf_counter()-start
    size=os.stat(path).st_size
    runs=[]
    changes={}
    for r in range(5):
        samples=defaultdict(list)
        for op,a,x,t,gold in workload(n,71+r,changes):
            if op=="write":
                raw=preference(a,x,gold)
            k=("pref",a,f"x{x}")
            t+=r*2000 if op=="write" else 0
            tic=time.perf_counter_ns()
            if branch:
                if op=="group": result=ledger.group(a)
                elif op=="graph": result=ledger.reach(a,2,t)
                elif op=="write": ledger.write_memory(raw,a,t)
                else: result=ledger.query_memory(k,t if op=="past" else float("inf"))[0]
            elif op=="write":
                key,b=encode_event(raw,a,t)
                item=int(key[2][1:])
                with db:
                    db.execute("INSERT INTO history(a,x,t,b,raw) VALUES(?,?,?,?,?)",(a,item,t,b,raw))
                    if mode!="scan":
                        old=db.execute("SELECT b FROM current WHERE a=? AND x=?",(a,item)).fetchone()[0]
                        if mode=="cached":
                            db.execute("UPDATE counts SET p=p+? WHERE a=?",(old-b,a))
                    db.execute("UPDATE current SET b=? WHERE a=? AND x=?",(b,a,item))
                if mode=="python_cache": cache[a]+=old-b
            elif op=="group":
                if mode=="scan":
                    p=db.execute("SELECT sum(b=1) FROM current WHERE a=?",(a,)).fetchone()[0]
                elif mode=="cached":
                    p=db.execute("SELECT p FROM counts WHERE a=?",(a,)).fetchone()[0]
                else: p=cache[a]
                result=(0,p,64-p,0)
            elif op=="graph":
                result={z[0] for z in db.execute("""SELECT y.x FROM history x JOIN history y ON x.x=y.a
                   WHERE x.a=? AND x.b=0 AND y.b=0 AND x.t<=? AND y.t<=?""",(a,t,t))}
            elif op=="now":
                result=db.execute("SELECT b FROM current WHERE a=? AND x=?",(a,x)).fetchone()[0]
            else:
                result=db.execute("SELECT b FROM history WHERE a=? AND x=? AND t<=? ORDER BY t DESC LIMIT 1",(a,x,t)).fetchone()[0]
            samples[op].append(time.perf_counter_ns()-tic)
            if op=="write":
                result=ledger.query_memory(k)[0] if branch else db.execute("SELECT b FROM current WHERE a=? AND x=?",(a,x)).fetchone()[0]
            if result!=gold: raise AssertionError((mode,n,op,a,x,result,gold))
        runs.append({op:[sorted(v)[int(len(v)*q)-1]/1000 for q in (.5,.95,.99)] for op,v in samples.items()})
    db.close()
    return dict(n=n,mode=mode,bytes=size,setup_s=setup,checks=10000,runs_us=runs)

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as folder:
        for n in (10000,100000,1000000):
            for mode in ("branch","scan","cached","python_cache"):
                print(json.dumps(run(n,mode,f"{folder}/{mode}{n}")),flush=True)

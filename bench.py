"""Run python bench.py [--dense LOCAL_SENTENCE_TRANSFORMER_PATH]."""
from branch import *
import argparse, random, math, tempfile, time, os, json, statistics, sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--dense")
args=p.parse_args()
r=random.Random(71)
L=Ledger()
results={"python":sys.version,"seed":71}
def test(name,pairs):
    pairs=list(pairs)
    results[name]=[sum(a==b for a,b in pairs),len(pairs)]
def get(k,t=100,known=None): return L.query_memory(k,t,known)[0]
def put(a,v,x,t):return L.write_memory(f"{a} {v} {x}",a,t)
def key(a,x):return ("pref",a,x)
def sign(i):return 1+i%2
def verb(i):return ["likes","hates"][i%2]
# Five reversals after initial observation. Arrival order independent of valid time.
order=[]
for i in range(1000):
    a=f"a{i}"
    times=list(range(6));r.shuffle(times)
    for t in times: put(a,verb(t+i),"tea",t)
    order.append(times[-1])
test("as_of",((get(key(f"a{i}","tea"),t),sign(i+t)) for i in range(1000) for t in range(6)))
test("last_arrival_current",((sign(i+order[i]),sign(i+5)) for i in range(1000)))
test("ignore_time",((get(key(f"a{i}","tea")),sign(i+t)) for i in range(1000) for t in range(6)))
for i in range(1000):
    a=f"a{i}"
    put(a,verb(i),"tea",5)
test("tie",((get(key(f"a{i}","tea")),BOTH) for i in range(1000)))
test("before_tie",((get(key(f"a{i}","tea"),5,6000),sign(i+5)) for i in range(1000)))
docs=[]; queries=[]; role=[]
for i in range(500):
    a,c,x=f"p{i}",f"q{i}",f"box{i}"
    for s,d in [(a,c),(c,a)]:
        docs.append(f"{s} gave {x} to {d}")
        queries.append(f"{d} received {x} from {s}")
        L.write_memory(docs[-1],s,1)
        role.append(L.query_memory(encode_event(queries[-1],d,1)[0])[1]==[7000+len(docs)])
results["role_unique_witness"]=[sum(role),len(role)]
def score(rank):
    return {f"recall@{k}":sum(i in row[:k] for i,row in enumerate(rank))/len(rank) for k in [1,5]}
def bm25(docs,queries):
    D=[Counter(d.split()) for d in docs]
    df=Counter(w for d in D for w in d)
    avg=sum(map(lambda d:d.total(),D))/len(D)
    for q in queries:
        terms={w:math.log((len(D)+1)/(df[w]+.5)) for w in set(q.split()) if df[w]}
        def value(i):
            d=D[i]
            k=1.2*(.25+.75*d.total()/avg)
            return sum(idf*2.2*d[w]/(d[w]+k) for w,idf in terms.items())
        yield sorted(range(len(D)),key=value,reverse=True)[:5]
results["bm25_roles_all_valid"]=score(list(bm25(docs,queries)))
if args.dense:
    from sentence_transformers import SentenceTransformer
    model=SentenceTransformer(args.dense,device="cpu")
    enc=lambda s:model.encode(s,normalize_embeddings=True)
    results["dense_roles"]=score((-(enc(queries)@enc(docs).T)).argsort(kind="stable")[:,:5])
for i in range(1000):
    for j in range(3):
        a=f"n{i}_{j}"
        for b in [f"n{i}_{j+1}",f"dead{i}_{j}"]:
            L.write_memory(f"{a} follows {b}",a,1)
test("three_hop",((L.reach(f"n{i}_0",3,2),{f"n{i}_3",f"dead{i}_2"}) for i in range(1000)))
for name,template in [("alias","{} enjoys tea"),("unseen","{} is fond of tea"),("typo","{} lieks tea"),("negated","{} does not like tea")]:
    test(name,((encode_event(template.format(a),a,1),(key(a,"tea"),1) if name!="negated" else None) for a in (f"a{i}" for i in range(1000))))
# Compare all live counts against independent brute-force array after every mutation
arr=[0]*64;check=[];majority=0
for t in range(2000):
    j=r.randrange(64);b=r.randrange(2)
    put("user",verb(b),f"x{j}",t)
    arr[j]=sign(b)
    node=r.randrange(1,128);width=128>>node.bit_length();start=node*width-64
    gold=[arr[start:start+width].count(s) for s in range(4)]
    check.append(tuple(gold)==L.group("user",node))
    majority+=int(max(gold)!=width and max(gold[1:3])>width/2)
results["live_histogram"]=[sum(check),len(check)]
results["unsafe_strict_majority_as_uniform"]=majority
for pattern in ("block","alternating","random","one_exception"):
    for j in range(64):
        b={"block":j//32,"alternating":j%2,"random":r.randrange(2),"one_exception":int(j==63)}[pattern]
        put(pattern,verb(b),f"x{j}",1)
    code=L.consolidate_sleep_cycle(pattern)
    for v,s in code:
        w=128>>v.bit_length()
        assert all(get(key(pattern,f"x{j}"))==s for j in range(v*w-64,v*w-64+w))
    packed=pack_snapshot(L,pattern)
    assert unpack_snapshot(packed,6)==[get(key(pattern,f"x{j}")) for j in range(64)]
    results[pattern+"_bytes"]=len(packed)
    results[pattern+"_terminals"]=len(code)
test("repaired",((encode_event(repair(f"u{i} lieks tea",f"u{i}"),f"u{i}",1),(key(f"u{i}","tea"),1)) for i in range(1000)))
# Negative control: 'lives' is a valid verb one substitution from 'likes'.
test("repair_reject_lives",((encode_event(repair(f"u{i} lives here",f"u{i}"),f"u{i}",1),None) for i in range(1000)))
with tempfile.TemporaryDirectory() as d:
    path=str(Path(d)/"db")
    db=Ledger(path)
    t=time.perf_counter()
    for i in range(10000): db.write_memory(f"u{i//64} likes x{i%64}",f"u{i//64}",i)
    db.db.close()
    results["sqlite_write_s"]=time.perf_counter()-t
    results["sqlite_bytes"]=os.stat(path).st_size
    t=time.perf_counter();db=Ledger(path);results["replay_s"]=time.perf_counter()-t
    flat={f"u{i}":bytes([1]*64) for i in range(156)}
    for name,fn in [("byte_array",lambda a:tuple(flat[a].count(s) for s in range(4))),("count",lambda a:db.group(a)),("scan",lambda a:tuple(Counter(db.query_memory(key(a,f"x{j}"))[0] for j in range(64)).items()))]:
        dt=[]
        for i in range(5000):
            a=f"u{i%156}";t=time.perf_counter_ns();val=fn(a);dt.append(time.perf_counter_ns()-t)
            assert val==((0,64,0,0) if name!="scan" else ((1,64),))
        results[name+"_p50_p95_us"]=[statistics.median(dt)/1000,sorted(dt)[4749]/1000]
    db.db.close()
print(json.dumps(results,indent=2))

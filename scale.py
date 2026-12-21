"""Fresh-process replay benchmark. Linux only. One batch transaction for fixture setup."""
from branch import Ledger
import tempfile,time,sys,json,os
def rss():
    with open("/proc/self/statm") as f: return int(f.read().split()[1])*os.sysconf("SC_PAGE_SIZE")
n=int(sys.argv[1])
with tempfile.TemporaryDirectory() as d:
    path=d+"/ledger"
    x=Ledger(path)
    with x.db:
        x.db.executemany("INSERT INTO log(text,actor,t,pol,src) VALUES(?,?,?,?,?)",
          ((f"u{i//64} likes x{i%64}",f"u{i//64}",i,None,"self") for i in range(n)))
    x.db.close()
    base=rss()
    start=time.perf_counter()
    y=Ledger(path)
    delta=time.perf_counter()-start
    assert len(y.times)==n
    print(json.dumps(dict(events=n,rss_delta=rss()-base,journal_bytes=os.stat(path).st_size,replay_seconds=delta)))

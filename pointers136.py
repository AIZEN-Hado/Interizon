"""Versioned disagreement projection with a full-history SQLite control."""
import json
from pathlib import Path
import random
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter_ns

SEEDS = (13613,13637,13679)
N = 10000
RAW = '''
CREATE TABLE event(id INTEGER PRIMARY KEY, key INTEGER, stamp INTEGER, value INTEGER);
CREATE INDEX lookup ON event(key,stamp,id,value);
'''
PROJECTED = '''
CREATE TABLE state(
    key INTEGER, stamp INTEGER, source INTEGER, value INTEGER, conflict INTEGER,
    PRIMARY KEY(key,stamp)
) WITHOUT ROWID;
'''
UPSERT = '''
INSERT INTO state(source,key,stamp,value,conflict) VALUES(?,?,?,?,0)
ON CONFLICT(key,stamp) DO UPDATE SET
    conflict=state.conflict OR state.value<>excluded.value,
    source=min(state.source,excluded.source),
    value=CASE WHEN excluded.source<state.source THEN excluded.value ELSE state.value END
'''
CONTROL = '''
SELECT stamp,min(id),min(value),min(value)<>max(value)
FROM event WHERE key=:key AND stamp=(
    SELECT max(stamp) FROM event WHERE key=:key AND stamp<=:cutoff
) GROUP BY stamp
'''
FAST = '''
SELECT stamp,source,value,conflict FROM state
WHERE key=:key AND stamp<=:cutoff ORDER BY stamp DESC LIMIT 1
'''

def value(row):
    if row is None:
        return None
    stamp,source,claim,conflict=row
    return (stamp,None,None) if conflict else (stamp,source,claim)

def write(db,rows,project):
    with db:
        db.executemany('INSERT INTO event VALUES(?,?,?,?)',rows)
        if project:
            db.executemany(UPSERT,rows)

def oracle(observations,key,cutoff):
    cases=[r for r in observations.get(key,()) if r[2]<=cutoff]
    if cases:
        stamp=max(r[2] for r in cases)
        latest=[r for r in cases if r[2]==stamp]
        ident,_,_,claim=min(latest)
        return (stamp,ident,claim) if len({r[3] for r in latest})==1 else (stamp,None,None)
    return None

def trial(seed,bursts,root):
    rng=random.Random(seed)
    # Unsorted arrival order and IDs deliberately exercise replacement.
    slots=[(rng.randrange(64),rng.randrange(256),rng.randrange(4))
           for _ in range(80 if bursts else N)]
    rows=[(i,*slots[i%len(slots)]) for i in range(1,N+1)]
    if bursts:
        rows=[(i,k,t,(v+1)%4 if i%137==0 else v) for i,k,t,v in rows]
    rng.shuffle(rows)
    paths=[root/f'{seed}-{bursts}-{method}.sqlite' for method in ('raw','both')]
    connections=[sqlite3.connect(path) for path in paths]
    for db in connections:
        db.executescript(RAW)
    connections[1].executescript(PROJECTED)
    writes=[0,0]
    queries=[[],[]]
    observations={}
    checked=conflicts=0
    for offset in range(0,N,1000):
        batch=rows[offset:offset+1000]
        for i,db in enumerate(connections):
            start=perf_counter_ns()
            write(db,batch,bool(i))
            writes[i]+=perf_counter_ns()-start
        for i,k,t,v in batch:
            observations.setdefault(k,[]).append((i,k,t,v))
        for db in connections:
            db.close()
        connections=[sqlite3.connect(path) for path in paths]
        for _ in range(180):
            k,c=rng.randrange(68),rng.randrange(-1,258)
            gold=oracle(observations,k,c)
            checked+=1
            conflicts+=gold is not None and gold[1] is None
            for i,(db,query) in enumerate(zip(connections,(CONTROL,FAST),strict=True)):
                start=perf_counter_ns()
                row=db.execute(query,dict(key=k,cutoff=c)).fetchone()
                queries[i].append(perf_counter_ns()-start)
                assert value(row)==gold,(seed,offset,k,c,gold,row)
    for db in connections:
        db.close()
    return dict(seed=seed,bursts=bursts,events=N,queries=checked,conflicts=conflicts,
                disk_bytes=[p.stat().st_size for p in paths],
                write_ms=[round(t/1e6,3) for t in writes],
                query_p95_us=[round(sorted(t)[int(.95*len(t))-1]/1e3,3) for t in queries])

def run():
    with TemporaryDirectory() as location:
        return [trial(seed,bursts,Path(location)) for seed in SEEDS for bursts in (False,True)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

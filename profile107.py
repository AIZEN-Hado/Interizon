"""Fresh-process journal profile. Wall timings are measurements, not fixtures."""
import argparse
import json
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import tempfile

from clarify82 import Clarified
from journal105 import fixture,replay,RATES

SEEDS=(10707,10719,10733)
SIZES=(260,1300)

def worker(size,indexed,seed):
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'bench.db'
        rows,wall=replay(path,fixture(seed,RATES['stable'],size),'exact',seed,indexed=indexed)
        db=Clarified(path)
        plan=db.db.execute('EXPLAIN QUERY PLAN SELECT id,t FROM journal WHERE actor=? AND t<=? AND id<=?',
                           ('speaker0',6,20)).fetchall()
        db.db.close()
        return dict(rows=rows, wall_s=round(wall,6),
                    rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    plan=[r[-1] for r in plan])

def run():
    out={}
    for size in SIZES:
        entries={str(flag):[] for flag in (False,True)}
        for seed in SEEDS:
            measures=[json.loads(subprocess.check_output([sys.executable,__file__,'--worker',
                                                      str(size),str(int(flag)),str(seed)]))
                      for flag in (False,True)]
            a,b=(x['rows'].copy() for x in measures)
            a.pop('bytes')
            b.pop('bytes')
            assert a==b
            assert all(r['rows']['integrity_ok'] for r in measures)
            for flag,r in zip((False,True),measures):
                entries[str(flag)].append(r)
        out[str(size)]={flag:dict(median_seconds=statistics.median(r['wall_s'] for r in batch),
                                  median_rss_kib=statistics.median(r['rss_kib'] for r in batch),
                                  median_bytes=statistics.median(r['rows']['bytes'] for r in batch),
                                  measurements=batch) for flag,batch in entries.items()}
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--worker',type=int,nargs=3)
    a=p.parse_args()
    print(json.dumps(worker(*a.worker) if a.worker else run(),indent=2))

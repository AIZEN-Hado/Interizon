"""Reproduce journal signals and semantics without requiring repeatable timings."""
import json,os,subprocess,sys
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"

def strip(x):
    if isinstance(x,list):
        return list(map(strip,x))
    if isinstance(x,dict):
        return {k:strip(v) for k,v in x.items()
                if k not in {'seconds','baseline_s','target_first_s','wall_s','rss_kib','median_seconds','median_rss_kib'}}
    return x

for name in ['journal105','lexical106','reader109','lazy110','ordered112','hybrid113']+(
        ['profile107','target108','batch111'] if '--full-profile' in sys.argv else []):
    actual=json.loads(subprocess.check_output([sys.executable,name+'.py']))
    expected=json.loads(Path(name+'.json').read_text())
    assert strip(actual)==strip(expected),name
    print(name,'verified',flush=True)

"""Reproduce deterministic outcomes of all proof-memory experiments."""
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
TIMINGS={'ms_write','median_us','expansion_median_us','write_batch_us','total_write_ms','read_us'}

def stable(value):
    if isinstance(value,dict):
        return {k:stable(v) for k,v in value.items() if k not in TIMINGS}
    return value

if __name__=='__main__':
    for script,output in [('proof_bench','proof144'),('receipt145','receipt145'),
                          ('receipt146','receipt146')]:
        replay=json.loads(subprocess.check_output([sys.executable,script+'.py'],cwd=ROOT))
        recorded=json.loads((ROOT/(output+'.json')).read_text())
        assert stable(replay)==stable(recorded),script
        print(script,'verified',flush=True)

"""Replay serially and verify every historical and withdrawal read."""
import json
import subprocess
import sys
from pathlib import Path

def check_history(data):
    if isinstance(data,list):
        for row in data:
            check_history(row)
    elif isinstance(data,dict):
        if 'late' in data and 'online' in data:
            assert data['late']==data['online']
            for phase in ('past','other','withdraw'):
                for mode,counts in data[phase].items():
                    assert counts=={'old_hit':sum(data['late'][mode].values())},(phase,mode,counts)
        else:
            for row in data.values():
                check_history(row)

for name in 'clause66 paired67 local68 origin69 subject70 subject71 adjacent72 roster73 region74'.split():
    value=json.loads(subprocess.check_output([sys.executable,name+'.py']))
    assert value==json.loads(Path(name+'.json').read_text())
    check_history(value)
    print(name,'verified',flush=True)

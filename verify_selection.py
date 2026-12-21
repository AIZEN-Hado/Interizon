import json
import subprocess
import sys
from pathlib import Path

for name in ('selection87','qualify88','race89','budget90'):
    current=json.loads(subprocess.check_output([sys.executable,name+'.py']))
    assert current==json.loads(Path(name+'.json').read_text()),name
    print(name,'verified',flush=True)

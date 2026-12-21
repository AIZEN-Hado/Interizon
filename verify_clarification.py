import json
import subprocess
import sys
from pathlib import Path

for name in ('replay82','speech83','snapshot84','token85'):
    current=json.loads(subprocess.check_output([sys.executable,name+'.py']))
    assert current==json.loads(Path(name+'.json').read_text()),name
    print(name,'verified',flush=True)

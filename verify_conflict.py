"""Run all frozen checks serially from repository root."""
import sys,json,subprocess
from pathlib import Path
for name in 'conflict55 suffix56 repeat57 binding58 real59 ceiling60 scope61'.split():
    current=json.loads(subprocess.check_output([sys.executable,name+'.py',sys.argv[1]]))
    if current!=json.loads(Path(name+'.json').read_text()):raise RuntimeError(name)
    print(name,'verified',flush=True)

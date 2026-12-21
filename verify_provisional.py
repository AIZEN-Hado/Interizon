"""Run all frozen checks serially from repository root."""
import sys,json,subprocess
from pathlib import Path
for name in 'replay48 pairs49 shift50 language51 audit52 role53 audit54'.split():
    current=json.loads(subprocess.check_output([sys.executable,name+'.py',sys.argv[1]]))
    if current!=json.loads(Path(name+'.json').read_text()):raise RuntimeError(name)
    print(name,'verified',flush=True)

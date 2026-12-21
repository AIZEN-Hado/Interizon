"""Run all frozen checks serially from repository root."""
import sys,json,subprocess
from pathlib import Path
for name in 'spans scope licensed transfer_scope bilateral perturb guard confirm recurrence opportunities'.split():
    current=json.loads(subprocess.check_output([sys.executable,name+'.py',sys.argv[1]]))
    if current!=json.loads(Path(name+'.json').read_text()):raise RuntimeError(name)
    print(name,'verified',flush=True)

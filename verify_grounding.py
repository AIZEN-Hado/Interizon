"""Replay 195-198: verify_grounding.py SGD_ROOT MULTIWOZ_ROOT. Data digests are checked by equality."""
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
sgd,woz=map(lambda p:Path(p).resolve(),sys.argv[1:3])
for name,args in [('grounding195',[sgd/'train',sgd/'test']),('transfer196',[woz,sgd/'train','test']),
                  ('endtoend197',[woz,'test']),('memory198',[woz,'test'])]:
    actual=json.loads(subprocess.check_output([sys.executable,name+'.py',*map(str,args)],cwd=ROOT))
    assert actual==json.loads((ROOT/f'{name}.json').read_text()),name
    print(name,'reproduced',flush=True)

"""Replay 195-201: verify_grounding.py SGD_ROOT MULTIWOZ_ROOT TASKMASTER_WOZ_JSON. Data digests are checked by equality."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
sgd,woz,calls=map(lambda p:Path(p).resolve(),sys.argv[1:4])
cache=Path(tempfile.mkdtemp())/'readings'
subprocess.check_call([sys.executable,'channel200.py','build',str(woz),str(cache)],cwd=ROOT)
for name,args in [('grounding195',[sgd/'train',sgd/'test']),('transfer196',[woz,sgd/'train','test']),
                  ('endtoend197',[woz,'test']),('memory198',[woz,'test']),
                  ('readback199',['score',calls,'test','readback199_judged.json']),('channel200',[f'{cache}-test.pkl']),
                  ('recheck201',[f'{cache}-test.pkl'])]:
    actual=json.loads(subprocess.check_output([sys.executable,name+'.py',*map(str,args)],cwd=ROOT))
    assert actual==json.loads((ROOT/f'{name}.json').read_text()),name
    print(name,'reproduced',flush=True)

"""Verify the six frozen temporal and arithmetic score outputs on CPU."""
import json,os,subprocess,sys
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
data,dense=sys.argv[1:3]
for name,args in [('dates124',[data,dense]),('relative125',[data,dense]),
                  ('operand126',[data]),('numeric127',[data]),
                  ('numeric128',[data]),('scope129',[])]:
    result=json.loads(subprocess.check_output([sys.executable,name+'.py',*args]))
    assert result==json.loads(Path(name+'.json').read_text()),name
    print(name,'verified',flush=True)

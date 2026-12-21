"""Serial full-audit reproduction. Exit nonzero on any failure."""
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
data=sys.argv[1]
python=sys.executable

def check(args,name,structured=False):
    actual=subprocess.check_output([python,*args])
    expected=Path(name).read_bytes()
    if structured:
        assert json.loads(actual)==json.loads(expected),name
    else:
        assert actual==expected,name
    print(name,'verified',flush=True)

subprocess.run([python,'-m','unittest','discover','-q'],check=True)
for suite in ('preferences','spans','provisional','conflict','clauses','relation','clarification','selection'):
    subprocess.run([python,'verify_'+suite+'.py',data],check=True)
for split in ('dev','test'):
    check(['conversation.py',data,split],f'conv_{split}.jsonl')
for name in ('scope62','replay63','recover64','nested65','audit95','temporal96'):
    check([name+'.py'],name+'.json',True)
check(['audit92.py',data,'gold92.json'],'audit92.json',True)
check(['-c','from audit92 import audit; import json,sys; print(json.dumps(audit(sys.argv[1],"gold92.json",True)))',data],
      'audit93.json',True)
check(['audit94.py',data],'audit94.json',True)

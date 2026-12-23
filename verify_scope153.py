"""Full serial replay of the scope and delay results."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    corpus,dense=map(lambda x: Path(x).resolve(),sys.argv[1:3])
    spec=json.loads((root/'asset120.json').read_text())
    for label,path in [('corpus',corpus),('dense/model.onnx',dense/'model.onnx'),
                       ('dense/tokenizer.json',dense/'tokenizer.json')]:
        with path.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest()==spec[label]['sha256'],label
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    subprocess.run([sys.executable,'scope_audit147.py',corpus],cwd=root,check=True,env=env)
    for name in ('scopes147','scope148','scope149','scope150','delaybudget151','delaylate152','scope153'):
        args=[corpus,dense] if name=='scopes147' else []
        output=subprocess.check_output([sys.executable,name+'.py',*args],cwd=root,env=env)
        assert json.loads(output)==json.loads((root/f'{name}.json').read_text()),name
        print(f'{name} reproduced',flush=True)

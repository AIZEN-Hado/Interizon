"""Serial exact replay of conflict receipts and independent language results."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def stable(value):
    if isinstance(value,dict):
        return {k:stable(v) for k,v in value.items() if k!='median_us'}
    if isinstance(value,list):
        return [stable(v) for v in value]
    return value

if __name__=='__main__':
    corpus,dense=map(lambda p:Path(p).resolve(),sys.argv[1:3])
    assets=json.loads((ROOT/'asset172.json').read_text())|json.loads(
        (ROOT/'asset120.json').read_text())
    for label,path in [('contractnli',corpus),('dense/model.onnx',dense/'model.onnx'),
                       ('dense/tokenizer.json',dense/'tokenizer.json')]:
        with path.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest()==assets[label]['sha256'],label
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for name in ('witness170','witness171','contract172','contract173','contract174'):
        args=[corpus,dense] if name.startswith('contract') else []
        actual=json.loads(subprocess.check_output([sys.executable,name+'.py',*args],cwd=ROOT,env=env))
        frozen=json.loads((ROOT/f'{name}.json').read_text())
        assert stable(actual)==stable(frozen),name
        print(f'{name} reproduced',flush=True)

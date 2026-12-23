"""Serially validate the held-out numerical and versioned exception results."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def stable(obj):
    if isinstance(obj,dict):
        return {k:stable(value) for k,value in obj.items() if k!='median_us'}
    if isinstance(obj,list):
        return list(map(stable,obj))
    return obj

if __name__=='__main__':
    corpus,dense=map(lambda p:Path(p).resolve(),sys.argv[1:3])
    assets=json.loads((ROOT/'asset120.json').read_text())|json.loads(
        (ROOT/'asset158.json').read_text())
    for name,path in [('finqa',corpus),('dense/model.onnx',dense/'model.onnx'),
                      ('dense/tokenizer.json',dense/'tokenizer.json')]:
        with path.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest()==assets[name]['sha256'],name
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    experiments=['finqa162','finqa163']+[f'exceptions{n}' for n in range(164,170)]
    for name in experiments:
        args=[corpus,dense] if name.startswith('finqa') else []
        actual=json.loads(subprocess.check_output([sys.executable,name+'.py',*args],cwd=ROOT,env=env))
        previous=json.loads((ROOT/f'{name}.json').read_text())
        assert stable(actual)==stable(previous),name
        print(f'{name} reproduced',flush=True)

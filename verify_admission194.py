"""Verify two-clock claims, active probe transfer, and delayed approvals."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def local(name):
    return json.loads((ROOT/name).read_text())

if __name__=='__main__':
    dev,test,dense=map(lambda s:Path(s).resolve(),sys.argv[1:4])
    pins=local('asset180.json')|local('asset120.json')
    for name,path in [('dnli_dev',dev),('dnli_test',test),('dense/model.onnx',dense/'model.onnx'),
                      ('dense/tokenizer.json',dense/'tokenizer.json')]:
        with path.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest()==pins[name]['sha256'],name
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for name,args in [('temporal188',[dev,test,dense]),('temporal189',[dev,test,dense]),
                      ('hidden190',[]),('probe191',[]),('probe192',[]),
                      ('deferred193',[]),('deferred194',[])]:
        actual=json.loads(subprocess.check_output([sys.executable,name+'.py',*args],cwd=ROOT,env=env))
        assert actual==local(f'{name}.json'),name
        print(f'{name} reproduced',flush=True)

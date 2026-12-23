"""Reproduce the dialogue replay and coupled planning experiments in sequence."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent

def read(name):
    return json.loads((ROOT/name).read_text())

if __name__=='__main__':
    dev,test,dense=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    assets=read('asset180.json')|read('asset120.json')
    for name,path in [('dnli_dev',dev),('dnli_test',test),('dense/model.onnx',dense/'model.onnx'),
                      ('dense/tokenizer.json',dense/'tokenizer.json')]:
        with path.open('rb') as source:
            assert file_digest(source,'sha256').hexdigest()==assets[name]['sha256'],name
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for name,args in [('roles181',[dev,test]),('roles182',[dev,test]),
                      ('temporal183',[dev,test,dense]),('temporal184',[dev,test,dense]),
                      ('coupled185',[]),('coupled186',[]),('coupled187',[])]:
        if name=='coupled187' and '--sample-last' in sys.argv[4:]:
            from coupled187 import SEEDS,trial
            selected=(SEEDS.start,SEEDS.stop-1)
            with TemporaryDirectory() as root:
                actual=[row for seed in selected for row in trial(seed,Path(root)/str(seed))]
            expected=[row for row in read(name+'.json') if row['seed'] in selected]
            assert actual==expected,name
            print(f'{name} reproduced on first and last seeds',flush=True)
            continue
        result=json.loads(subprocess.check_output([sys.executable,name+'.py',*args],cwd=ROOT,env=env))
        assert result==read(name+'.json'),name
        print(f'{name} reproduced',flush=True)

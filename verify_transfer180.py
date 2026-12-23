"""Validate pinned language assets and serial results for 175–180."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def freeze(path):
    return json.loads(path.read_text())

if __name__=='__main__':
    contract,dense,dev,test=map(lambda p:Path(p).resolve(),sys.argv[1:5])
    assets=freeze(ROOT/'asset120.json')|freeze(ROOT/'asset172.json')|freeze(ROOT/'asset180.json')
    for key,path in [('contractnli',contract),('dense/model.onnx',dense/'model.onnx'),
                     ('dense/tokenizer.json',dense/'tokenizer.json'),
                     ('dnli_dev',dev),('dnli_test',test)]:
        with path.open('rb') as source:
            assert file_digest(source,'sha256').hexdigest()==assets[key]['sha256'],key
    environment=dict(os.environ,CUDA_VISIBLE_DEVICES='',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    cases=(('stance175',[contract,dense]),('delayrisk176',[]),('delaymix177',[]),
           ('delaydrift178',[]),('delaytight179',[]),('dialogue180',[contract,dev,test]))
    for name,args in cases:
        result=subprocess.check_output([sys.executable,name+'.py',*args],cwd=ROOT,env=environment)
        assert json.loads(result)==freeze(ROOT/f'{name}.json'),name
        print(f'{name} reproduced',flush=True)

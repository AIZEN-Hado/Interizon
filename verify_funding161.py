"""Full CPU replay for funding, delay forecast and FinQA experiments 154–161."""
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_text())

if __name__=='__main__':
    finqa,dense=map(lambda p:Path(p).resolve(),sys.argv[1:3])
    spec=read(ROOT/'asset158.json')|read(ROOT/'asset120.json')
    for label,path in [('finqa',finqa),('dense/model.onnx',dense/'model.onnx'),
                       ('dense/tokenizer.json',dense/'tokenizer.json')]:
        with path.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest()==spec[label]['sha256'],label
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    names=('funding154','delaypreq155','funding156','delayroll157','finqa158',
           'finqa159','finqa160','finqa161')
    for name in names:
        arguments=[finqa,dense] if name.startswith('finqa') else []
        output=subprocess.check_output([sys.executable,name+'.py',*arguments],cwd=ROOT,env=env)
        assert json.loads(output)==read(ROOT/f'{name}.json'),name
        print(f'{name} reproduced',flush=True)

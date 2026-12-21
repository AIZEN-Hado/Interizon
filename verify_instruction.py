"""Check pinned assets and one frozen model replay. --full reruns every CPU inference."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
from instruction130 import model,call,decode,execute,fixture,PROMPTS

def stamp(path):
    with Path(path).open('rb') as file:
        return hashlib.file_digest(file,'sha256').hexdigest()

def main():
    gguf,corpus,reader=sys.argv[1:4]
    local=json.loads(Path('asset130.json').read_text())
    base=json.loads(Path('asset120.json').read_text())
    assert stamp(gguf)==local['sha256']
    assert stamp(corpus)==base['corpus']['sha256']
    for file in ('model.onnx','tokenizer.json'):
        assert stamp(Path(reader)/file)==base['reader/'+file]['sha256']
    names=[('instruction130',[gguf]),('grounding131',[corpus,gguf,reader]),
           ('pointer132',[gguf])]
    if '--full' in sys.argv:
        for name,args in names:
            out=json.loads(subprocess.check_output([sys.executable,name+'.py',*args]))
            assert out==json.loads(Path(name+'.json').read_text()),name
            print(name,'verified',flush=True)
        return
    for name,args in names:
        doc=json.loads(Path(name+'.json').read_text())
        assert doc['metrics'],name
    first=next(fixture())
    prediction=decode(call(model(gguf),first,PROMPTS['proposal']))
    observed=json.loads(Path('instruction130.json').read_text())['details'][0]
    assert isinstance(prediction,dict)==observed['proposal_json']
    assert (execute(first,prediction) is not None)==observed['proposal_executed']
    print('Pinned assets and one CPU model replay verified.')

if __name__=='__main__':
    main()

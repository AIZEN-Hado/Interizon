"""Verify model and dataset identity, replay benchmark cases, optionally run all."""
import hashlib,json,os,subprocess,sys
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
from long120 import Dense,partition,ranks
from reader121 import Extractive,outcome
from ceiling122 import pick
from graph123 import rankcase

def main():
    corpus,dense_root,reader_root=map(Path,sys.argv[1:4])
    assets=json.loads(Path('asset120.json').read_text())
    for name,item in assets.items():
        path=corpus if name=='corpus' else (dense_root if name.startswith('dense') else reader_root)/name.split('/')[1]
        with path.open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==item['sha256'],path
    if '--full' in sys.argv:
        for name,args in [('long120',[corpus,dense_root]),('reader121',[corpus,dense_root,reader_root]),
                          ('ceiling122',[corpus,reader_root,'reader121.json']),('graph123',[corpus,dense_root])]:
            value=json.loads(subprocess.check_output([sys.executable,name+'.py',*args]))
            assert value==json.loads(Path(name+'.json').read_text()),name
            print(name,'verified',flush=True)
        return
    data=json.loads(corpus.read_text())
    pool={r["question_id"]:r for r in data}
    dense=Dense(dense_root)
    reading=Extractive(reader_root)
    outputs={name:json.loads(Path(name+'.json').read_text())
             for name in ('long120','reader121','ceiling122','graph123')}
    lookup={r['id']:r for r in outputs['long120']['rows']}
    chosen=outputs['reader121']['rows'][::31]
    for row in chosen:
        case=pool[row['id']]
        gold=set(case['answer_session_ids'])
        abstention=row['group']=='abstention'
        ranked=ranks(case,dense)
        for method,docs in ranked.items():
            assert len(gold&{sid for sid,_ in docs})==lookup[row['id']]['hits'][method]
            pred,score=reading.propose(case['question'],docs)
            got=outcome(pred,score,outputs['reader121']['threshold'],case['answer'],abstention)
            assert all(value==row['metrics'][method][key] for key,value in got.items())
    for row in outputs['ceiling122']['rows'][::23]:
        case=pool[row['id']]
        pred,score=reading.propose(case['question'],pick(case))
        assert outcome(pred,score,outputs['reader121']['threshold'],case['answer'],False)==row['metrics']
    for row in outputs['graph123']['rows'][::21]:
        case=pool[row['id']]
        gold=set(case['answer_session_ids'])
        assert {m:len(gold&set(ids)) for m,ids in rankcase(case,dense).items()}==row['hits']
    base={r['id'] for r in outputs['long120']['rows']}
    assert not base.intersection(r['id'] for r in outputs['graph123']['rows'])
    assert len(outputs['reader121']['rows'])==len(partition(data)['test'])==96
    print('All asset hashes and 12 sampled benchmark cases verified.')

if __name__=='__main__':
    main()

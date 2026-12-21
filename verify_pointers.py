"""Verify the pinned inputs and serially replay pointer experiments."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def verify(corpus, dense, sample137=False):
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='', OPENBLAS_NUM_THREADS='1',
               OMP_NUM_THREADS='1')
    assets = json.loads((ROOT/'asset120.json').read_text())
    for key, path in [('corpus',corpus),('dense/model.onnx',dense/'model.onnx'),
                      ('dense/tokenizer.json',dense/'tokenizer.json')]:
        with path.open('rb') as source:
            assert hashlib.file_digest(source,'sha256').hexdigest()==assets[key]['sha256'], key
    args = [(133,[dense]),(134,[dense]),(135,[corpus,dense]),(136,[]),(137,[corpus,dense])]
    if sample137:
        os.environ.update({k:env[k] for k in ('CUDA_VISIBLE_DEVICES','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')})
        from long120 import Dense
        from pointers137 import run_case, sample
        cases=list(sample(json.loads(corpus.read_text())))
        expected=json.loads((ROOT/'pointers137.json').read_text())['rows']
        assert [c['question_id'] for c in cases]==[r['id'] for r in expected]
        dense_model=Dense(dense)
        for i in (0,23):
            assert run_case(cases[i],dense_model)[0]==expected[i]
        print('137 disjoint case IDs and two sampled scored rows verified',flush=True)
        return
    for experiment,paths in args:
        base = f'pointers{experiment}'
        actual = json.loads(subprocess.check_output([sys.executable,f'{base}.py',*paths],
                                                    cwd=ROOT,env=env))
        saved = json.loads((ROOT/f'{base}.json').read_text())
        if experiment==135:
            actual.pop('mean_shared_dense_ms')
            saved.pop('mean_shared_dense_ms')
        if experiment==137:
            actual.pop('mean_shared_rerank_ms')
            saved.pop('mean_shared_rerank_ms')
        if experiment==136:
            for row in actual+saved:
                row.pop('write_ms')
                row.pop('query_p95_us')
        assert actual==saved, experiment
        print(f'{experiment} counts and scored rows verified',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('corpus',type=Path)
    p.add_argument('dense',type=Path)
    p.add_argument('--sample137',action='store_true')
    a=p.parse_args()
    verify(a.corpus.resolve(),a.dense.resolve(),a.sample137)

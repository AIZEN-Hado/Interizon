"""Repeat LoCoMo evidence retrieval with a frozen local dense control."""
import json
import sys
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from conversation import benchmark, scores

def methods(records,questions):
    yield from scores(records,questions)
    vec=TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True,dtype=np.float32)
    docs=vec.fit_transform([record[0] for record in records])
    svd=TruncatedSVD(n_components=128,n_iter=7,random_state=94)
    dense_docs=normalize(svd.fit_transform(docs))
    yield 'lsa128',normalize(svd.transform(vec.transform(questions))) @ dense_docs.T

def report(path):
    data=list(benchmark(path,'test',methods))
    modes=('word','context','lsa128')
    def summarize(rows,mode):
        found=[sum(rank<=5 for rank in r['hits'][mode]) for r in rows]
        return np.array([len(rows),sum(n==r['size'] for r,n in zip(rows,found)),
                         sum(2*n/(5+r['size']) for r,n in zip(rows,found))])
    rng=np.random.default_rng(94)
    draws=rng.integers(0,len(data),size=(10000,len(data)))
    result={}
    for group in ('all','single_session','multi_session','category_2','category_3'):
        def keep(row):
            return {'all':True,'single_session':row['sessions']==1,'multi_session':row['sessions']>1,
                    'category_2':row['category']==2,'category_3':row['category']==3}[group]
        cells={m:np.array([summarize([r for r in d['rows'] if keep(r)],m) for d in data]) for m in modes}
        stats={}
        for m,cell in cells.items():
            n,complete,f1=cell.sum(axis=0)
            stats[m]=dict(n=int(n),complete=int(complete),evidence_f1=round(f1/n,6))
        for base in ('word','lsa128'):
            counts=cells[base][draws].sum(axis=1)[:,0]
            gain=(cells['context']-cells[base])[draws].sum(axis=1)[:,1]
            stats[f'context_minus_{base}_complete_pp_ci']=np.round(
                np.percentile(100*gain[counts>0]/counts[counts>0],[2.5,97.5]),3).tolist()
        result[group]=stats
    return result

if __name__=='__main__':
    print(json.dumps(report(sys.argv[1]),indent=2))

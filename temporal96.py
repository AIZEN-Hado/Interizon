import json
import random
import tempfile
from collections import Counter
from pathlib import Path
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer,TfidfVectorizer
from sklearn.preprocessing import normalize
from branch import Ledger
from language import bm25

SEED=9607
def reduce_rows(items):
    if not items:
        return 0,()
    highest=max(t for t,i,b in items)
    current=[(i,b) for t,i,b in items if t==highest]
    return sum({b for _,b in current}),tuple(sorted(i for i,_ in current))

def run():
    rng=random.Random(SEED)
    records=[]
    requests=[]
    actors=('ada','ben','cora','dax')
    for stage in range(32):
        for i in range(40):
            a=rng.choice(actors)
            k=f'x{rng.randrange(32)}'
            b=rng.randint(1,2)
            t=max(0,stage-rng.randrange(4))
            records.append((a,k,b,t))
        if stage%2==0:
            records.extend([('ada','x0',1,stage),('ada','x0',2,stage),
                            ('ben','x0',1,stage),('dax','x0',2,stage)])
        known=len(records)
        for i in range(8):
            a='ada' if i<4 else rng.choice(actors)
            k='x0' if i<4 else f'x{rng.randrange(34)}'
            requests.append((a,k,max(0,stage-i%3),known-(2 if i%2 else 0)))
    texts=[f'{a} {"likes" if b==1 else "hates"} {k}' for a,k,b,t in records]
    train_cut=128
    word=CountVectorizer().fit(texts[:train_cut])
    # Schema tokens are known in advance. Only fitting statistics are prefix-restricted.
    vocab=sorted(set(word.get_feature_names_out())|set(actors)|{f'x{i}' for i in range(34)})
    word=CountVectorizer(vocabulary=vocab)
    matrix=word.transform(texts).astype(float)
    tf=TfidfVectorizer(vocabulary=vocab).fit(texts[:train_cut])
    svd=TruncatedSVD(n_components=24,n_iter=7,random_state=SEED).fit(tf.transform(texts[:train_cut]))
    dense=normalize(svd.transform(tf.transform(texts)))
    scores={name:Counter() for name in ('indexed','temporal_bm25','temporal_lsa')}
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'ledger'
        db=Ledger(path)
        for i,((a,k,b,t),txt) in enumerate(zip(records,texts),1):
            assert db.write_memory(txt,a,t)==i
        db.db.close()
        db=Ledger(path)
        for a,k,t,known in requests:
            legal=np.array([i for i,(_,_,_,when) in enumerate(records[:known]) if when<=t])
            def decode(ids):
                return reduce_rows([(records[i][3],int(i)+1,records[i][2]) for i in ids
                                    if records[i][:2]==(a,k)])
            gold=decode(legal)
            sign,refs=db.query_memory(('pref',a,k),t,known)
            answers={'indexed':(sign,tuple(sorted(refs)))}
            query=f'{a} {k}'
            if len(legal)==0:
                answers.update(temporal_bm25=(0,()),temporal_lsa=(0,()))
            else:
                sparse=(word.transform([query]).sign()@bm25(matrix[legal])).toarray()[0]
                latent=(normalize(svd.transform(tf.transform([query]))) @ dense[legal].T)[0]
                for n,weights in [('temporal_bm25',sparse),('temporal_lsa',latent)]:
                    order=sorted(zip(legal,weights),key=lambda x:(float(x[1]),records[x[0]][3],x[0]),reverse=True)
                    answers[n]=decode([idx for idx,_ in order[:5]])
            for n,answer in answers.items():
                d=scores[n]
                d.update(total=1,sign=int(answer[0]==gold[0]),exact=int(answer==gold),
                         unsupported=int(answer[0]!=0 and gold[0]==0),
                         stale_or_wrong_sign=int(answer[0] not in (0,gold[0]) and gold[0]!=0),
                         missed=int(answer[0]==0 and gold[0]!=0))
                if gold[0]==3:
                    d['conflict_total']+=1
                    d['conflict_correct']+=answer[0]==3
        db.db.close()
    return scores
if __name__=='__main__':
    print(json.dumps(run(),indent=2))

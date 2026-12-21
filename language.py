"""Unsupervised expansion from corpus contexts. Intent labels are for scoring only."""
import csv, json, sys, re, hashlib, unicodedata
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS
from sklearn.preprocessing import normalize

HASHES={'test':'799687a8367359432985b8b13d85a2baf73f92dd',
        'train':'98e2543cf482d0dca7bfb175ebe35d98efad95be'}

def read(folder,split):
    p=Path(folder)/(split+'.csv')
    data=p.read_bytes()
    blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    if blob!=HASHES[split]: raise ValueError('Use original unmodified PolyAI files')
    with p.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))

def words(s):
    return re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKC",s).lower().replace("n't"," not"))

def unique_examples(rows):
    seen=set()
    for r in rows:
        k=tuple(words(r['text']))
        if k not in seen:
            yield r
            seen.add(k)

def build_graph(texts,vocab,kind):
    """Nonnegative feature profiles indexed by whole-document or directional context."""
    m=len(vocab)
    hist=Counter()
    for text in texts:
        ids=[vocab[w] for w in words(text)]
        for i,x in enumerate(ids):
            if kind=='context':
                neighbors={y for y in ids if y!=x}
            else:
                neighbors={y+m*(j-i+2) for j,y in enumerate(ids) if 0<abs(j-i)<=2}
            hist.update((x,y) for y in neighbors)
    a,b=zip(*hist)
    H=csr_matrix((list(hist.values()),(a,b)),shape=(m,m*5),dtype=float)
    # Downweight frequent contexts, then L1 normalize. Hellinger affinity of rows.
    H=H.multiply(1/np.sqrt(1+H.sum(axis=0).A1))
    F=normalize(H,norm='l1').sqrt()
    return (F@F.T).tocsr()

def links(affinity,names,df):
    valid=(df>=6)&(df<900)&np.array([v not in ENGLISH_STOP_WORDS for v in names])
    affinity=affinity.multiply(valid).multiply(valid[:,None]).tocsr()
    affinity.setdiag(0)
    affinity.eliminate_zeros()
    rows=[];cols=[];values=[]
    for i in np.flatnonzero(valid):
        vec=affinity.getrow(i)
        for j in vec.data.argsort()[-3:]:
            s=vec.data[j]
            if s>=.23:
                rows.append(i);cols.append(vec.indices[j]);values.append(s*s)
    graph=csr_matrix((values,(rows,cols)),shape=affinity.shape)
    return graph.minimum(graph.T)

def bm25(X):
    df=X.getnnz(axis=0)
    idf=np.log((X.shape[0]+1)/(df+.5))
    D=X.tocoo()
    length=X.sum(axis=1).A1
    k=1.2*(.25+.75*length/length.mean())
    D.data=2.2*D.data*idf[D.col]/(D.data+k[D.row])
    return D.tocsr().T

def top(Q,D):
    result=[]
    for i in range(0,Q.shape[0],128):
        scores=(Q[i:i+128]@D).toarray()
        result.extend(np.argsort(-scores,kind='stable',axis=1)[:,:5])
    return np.array(result)

def experiment(folder):
    train=read(folder,'train')
    test=read(folder,'test')
    # Shuffle training rows to avoid category ordering as tie breaker.
    np.random.default_rng(71).shuffle(train)
    texts=[r['text'] for r in train]
    queries=[r['text'] for r in test]
    vec=CountVectorizer(analyzer=words,dtype=np.float64)
    X=vec.fit_transform(texts)
    Q=vec.transform(queries).sign()
    D=bm25(X)
    names=vec.get_feature_names_out()
    seen={tuple(words(t)) for t in texts}
    fresh=np.array([tuple(words(t)) not in seen for t in queries])
    context,role=[build_graph(texts,vec.vocabulary_,k) for k in ['context','role']]
    ranks={'bm25':top(Q,D)}
    for k,sim in [('context',context),('position',role),('both',(context+role)*.5)]:
        G=links(sim,names,X.getnnz(axis=0))
        ranks[k]=top(Q+Q@G,D)
    grams=CountVectorizer(analyzer='char_wb',ngram_range=(3,4),min_df=3,dtype=np.float64)
    G=grams.fit_transform(texts)
    ranks['char_bm25']=top(grams.transform(queries).sign(),bm25(G))
    # Score only after all rankings are fixed.
    labels=np.array([r['category'] for r in train])
    gold=np.array([r['category'] for r in test])
    correct={k:labels[v]==gold[:,None] for k,v in ranks.items()}
    report={'test':len(test),'fresh':int(fresh.sum()),'train':len(train),'vocab':len(names)}
    for k,c in correct.items():
        before=correct['bm25'][:,0]
        now=c[:,0]
        # Bootstrap paired changes by intent, not independent word occurrences.
        delta=np.array([now[gold==g].mean()-before[gold==g].mean() for g in sorted(set(gold))])
        boot=np.random.default_rng(98).choice(delta,(10000,len(delta))).mean(axis=1)
        wrong=Counter(zip(gold[~now],labels[ranks[k][~now,0]]))
        report[k]=dict(top1=int(now.sum()),top5=int(c.any(axis=1).sum()),
            top1_fresh=int(now[fresh].sum()),fixed=int((now&~before).sum()),
            harmed=int((~now&before).sum()),delta_ci=np.quantile(boot,[.025,.975]).tolist(),
            confusions=wrong.most_common(5))
    return report

if __name__=='__main__':
    print(json.dumps(experiment(sys.argv[1]),indent=2))

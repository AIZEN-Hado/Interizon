"""Supervised follow-up. Training intent IDs stand in for resolved outcomes."""
import sys,json
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.preprocessing import normalize
from sklearn.svm import LinearSVC
from scipy.sparse import csr_matrix
from language import read,words

def features():
    return FeatureUnion([
        ("word",TfidfVectorizer(tokenizer=words,token_pattern=None,ngram_range=(1,2),sublinear_tf=True)),
        ("char",TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),min_df=3,sublinear_tf=True))])

def prototypes(x,y):
    n=y.max()+1
    assignment=csr_matrix((np.ones(len(y)),(y,np.arange(len(y)))),shape=(n,len(y)))
    sums=assignment@x
    center=normalize(sums)
    # Nearest rival classes are learned only from training utterances.
    cross=(center@center.T).toarray()
    np.fill_diagonal(cross,-np.inf)
    rivals=np.argsort(-cross,axis=1)[:,:4]
    neighbor=csr_matrix((np.full(n*4,.25),(np.repeat(np.arange(n),4),rivals.ravel())),
                        shape=(n,n))
    # Signed evidence discounted against a mixture of confusable intents.
    dist=normalize(sums,norm="l1")
    residual=dist.sqrt()-(neighbor@dist).sqrt()
    return center,normalize(residual)

def metrics(s,gold,threshold):
    order=np.argsort(-s,axis=1)
    gap=np.take_along_axis(s,order[:,:2],axis=1)
    ok=order[:,0]==gold
    accept=gap[:,0]-gap[:,1]>threshold
    return dict(top1=int(ok.sum()),top5=int((order[:,:5]==gold[:,None]).any(axis=1).sum()),
                accepted=int(accept.sum()),wrong_accepted=int((accept&~ok).sum()))

def run(folder):
    train=read(folder,'train')
    test=read(folder,'test')
    labels,y=np.unique([r['category'] for r in train],return_inverse=True)
    a,b=train_test_split(np.arange(len(train)),test_size=.2,stratify=y,random_state=56)
    fe=features()
    X=normalize(fe.fit_transform([train[i]['text'] for i in a]))
    Q=normalize(fe.transform([train[i]['text'] for i in b]+[r['text'] for r in test]))
    center,residual=prototypes(X,y[a])
    svm=LinearSVC(C=1,dual=True,random_state=17,max_iter=3000)
    svm.fit(X,y[a])
    c=(Q@center.T).toarray()
    d=(Q@residual.T).toarray()
    table={'centroid':c,'residual':d,'combined':c+d,'linear_svm':svm.decision_function(Q)}
    gold=np.searchsorted(labels,[r['category'] for r in test])
    result=dict(train=len(a),validation=len(b),test=len(test),features=X.shape[1])
    for k,s in table.items():
        val=s[:len(b)]
        top=np.sort(val,axis=1)[:,-2:]
        # Cover the highest-margin quarter on validation, without looking at test scores.
        threshold=float(np.quantile(top[:,1]-top[:,0],.75))
        result[k]=dict(threshold=threshold,validation=metrics(val,y[b],threshold),
                       test=metrics(s[len(b):],gold,threshold))
    return result

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),indent=2))

"""Journal-backed retrieval. All models get text, speaker, ordinal time and session IDs."""
import json,re,tempfile,hashlib,sys
from collections import Counter
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from branch import Ledger
from language import bm25

SHA="d95b872480b413d935821fdc3c84f8a8f5f29e73"
def corpus(path):
    data=Path(path).read_bytes()
    if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=SHA:
        raise ValueError("Unexpected LoCoMo version")
    return json.loads(data)

def journal(conv,path):
    db=Ledger(str(path))
    expected=[]
    sessions=sorted(int(k[8:]) for k in conv if re.fullmatch(r'session_\d+',k))
    for s in sessions:
        for turn in conv[f'session_{s}']:
            entry=(turn['text'],turn['speaker'],len(expected)+1,turn['dia_id'])
            expected.append(entry)
            db.write_memory(*entry[:3],src=entry[3])
    db.db.close()
    db=Ledger(str(path))
    records=db.db.execute("SELECT text,actor,t,src FROM log ORDER BY t").fetchall()
    pending=len(db.pending)
    db.db.close()
    if records!=expected: raise ValueError("journal mismatch")
    return records,pending

def tokenize(s):
    return re.findall(r"\w+",s.casefold())

def lexical(docs,qs,char=False):
    vec=CountVectorizer(analyzer='char_wb',ngram_range=(3,4),dtype=float) if char else CountVectorizer(analyzer=tokenize,dtype=float)
    x=vec.fit_transform(docs)
    return (vec.transform(qs).sign()@bm25(x)).toarray()

def scale(s):
    return s/np.maximum(1e-10,s.max(axis=1,keepdims=True))

def scores(records,questions):
    texts,speakers,times,ids=zip(*records)
    sessions=np.array([i.split(':')[0] for i in ids])
    word=lexical(texts,questions)
    char=lexical(texts,questions,True)
    yield 'word',word
    yield 'char',char
    blend=.45*scale(word)+.55*scale(char)
    yield 'blend',blend
    # Boost only when a query names exactly one known speaker.
    names=set(s.casefold() for s in speakers)
    who=[names.intersection(tokenize(q)) for q in questions]
    same=np.array([[float(s.casefold() in w and len(w)==1) for s in speakers] for w in who])
    bound=blend*(1+.55*same)
    yield 'speaker',bound
    # Propagate relevance through adjacent turns within one session.
    link=(sessions[1:]==sessions[:-1])
    adjacent=np.zeros_like(bound)
    adjacent[:,1:]+=blend[:,:-1]*link
    adjacent[:,:-1]+=blend[:,1:]*link
    context=bound+.22*adjacent*(1+.55*same)
    yield 'context',context
    yield 'spread',spread(context,sessions)

def spread(scores,sessions):
    """Return rank utilities for the first ten greedy selections."""
    work=scores.copy()
    out=np.zeros_like(work)
    rows=np.arange(len(work))
    for rank in range(min(10,len(sessions))):
        col=work.argmax(axis=1)
        out[rows,col]=10-rank
        work[sessions[None,:]==sessions[col,None]]*=.55
        work[rows,col]=-np.inf
    return out

def evaluate(sample,path,scorefn=scores):
    records,pending=journal(sample['conversation'],path)
    ids=[r[3] for r in records]
    # All questions see the entire preceding dialogue, never the QA annotations.
    qs=sample['qa']
    rankings={name:np.argsort(-s,axis=1,kind='stable')[:,:10] for name,s in
              scorefn(records,[q['question'] for q in qs])}
    counts=Counter(turns=len(records),pending=pending)
    out=[]
    for i,q in enumerate(qs):
        evidence=set(q.get('evidence',[]))
        if q['category']==5: counts['adversarial']+=1;continue
        if not evidence or not evidence.issubset(ids): counts['unscorable']+=1;continue
        ns=len({e.split(':')[0] for e in evidence})
        row=dict(conv=sample['sample_id'],index=i,category=q['category'],sessions=ns,
                 size=len(evidence),hits={})
        for method,rank in rankings.items():
            row['hits'][method]=[j+1 for j,v in enumerate(rank[i]) if ids[v] in evidence]
        out.append(row)
    return dict(id=sample['sample_id'],counts=counts,rows=out)

def benchmark(path,part,scorefn=scores):
    data=corpus(path)
    if part not in ('dev','test'): raise ValueError(part)
    with tempfile.TemporaryDirectory() as folder:
        for c in (data[:3] if part=='dev' else data[3:]):
            yield evaluate(c,Path(folder)/c['sample_id'],scorefn)

def report(file):
    data=[json.loads(line) for line in open(file)]
    rows=[r for d in data for r in d['rows']]
    print(sum((Counter(d['counts']) for d in data),Counter()),len(rows))
    for m in rows[0]['hits']:
        def full(r,k):return sum(j<=k for j in r['hits'][m])==r['size']
        print(m,*(sum(full(r,k) for r in rows) for k in (1,5,10)), 'multiple sessions',
              sum(full(r,5) for r in rows if r['sessions']>1),sum(r['sessions']>1 for r in rows))
if __name__=='__main__':
    for result in benchmark(sys.argv[1],sys.argv[2]): print(json.dumps(result))

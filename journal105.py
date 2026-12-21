"""CPU replay of conditional retrieval and explicit approvals."""
import argparse
from collections import Counter
import json
import random
import re
import resource
import tempfile
from pathlib import Path
from time import perf_counter

from calibrate101 import box
from clarify82 import Clarified
from frontier100 import PRIORS, design, terminal

SEEDS=(10511,10537,10561,10589)
METHODS=('prior','exact','bm25','explicit')
RATES={'stable':(.95,.05),'shifted':(.70,.25)}
FAMILIES=[('orchid','violet','I suppose this describes'),
          ('cobalt','umber','This user choice concerns'),
          ('quinoa','farro','We are reviewing the preference for'),
          ('saffron','anise','An updated setting might refer to')]


def tokens(text):
    return re.findall(r"\w+",text.casefold())


def fixture(seed,rate,n=260):
    rng=random.Random(seed)
    rows=[]
    for i in range(n):
        target,other,phrase=FAMILIES[i%len(FAMILIES)]
        p=rng.choice(PRIORS)
        truth=rng.random()<p
        positive=rng.random()<rate[0 if truth else 1]
        draw=rng.random()
        late=2 if draw<.55 else 5 if draw<.8 else None
        skew=rng.choice((0,1,4))
        rows.append((f'speaker{i}',target,other,phrase,p,truth,positive,late,skew))
    return rows


def lexical(query, docs):
    # BM25 on a three-row actor-scoped window. Ties prefer later ingestion.
    from math import log
    terms=set(tokens(query))
    bag=[tokens(text) for _,text in docs]
    avg=sum(map(len,bag))/len(bag)
    def score(item):
        i,words=item
        k=1.2*(.25+.75*len(words)/avg)
        val=sum(log((len(bag)+1)/(sum(t in d for d in bag)+.5))*2.2*words.count(t)/(words.count(t)+k)
                for t in terms if t in words)
        return val,i
    idx=max(enumerate(bag),key=score)[0]
    return docs[idx]


def policy_draw(seed):
    rng=random.Random(seed+10)
    source=design(box([1140,60],1200))
    choices={}
    for p,tree,w in source:
        choices.setdefault(p,[]).append((tree,w))
    def choose(p):
        rows=choices[p]
        return rng.choices([tree for tree,w in rows],weights=[w for tree,w in rows])[0]
    return choose


def replay(path,rows,method,seed,*,query=None,decoy=False,indexed=False):
    started=perf_counter()
    db=Clarified(path)
    if indexed:
        db.db.execute('create index if not exists actor_time on journal(actor,t,id)')
    probes=[]
    counts=Counter()
    choose=policy_draw(seed)
    for a,k,other,phrase,p,truth,signal,late,skew in rows:
        first=db.write(a,0,f'I hate {k}.')
        candidate=db.write(a,1,f'Maybe I like {k}.')
        label='supports' if signal else 'disputes'
        evidence=db.write(a,2,f'{phrase} {k}. Evidence {label}.')
        draft=(f'Evidence disputes {k}. {phrase} preference for {other}.' if decoy
               else f'{a} {k} preference review draft for {other}. Evidence supports.')
        db.write(a,2,draft)
        last=db.write(a,2,f'{a} {k} preference review checklist for {other}.')
        selected=None
        status='defer'
        if method=='prior':
            status=terminal(p,.955)
        elif method in ('exact','bm25'):
            tree=choose(p)
            if isinstance(tree,tuple):
                counts['read']+=1
                got,raw=(evidence,f'Evidence {label}.') if method=='exact' else lexical(
                    query(a,k) if query else f'{a} {k} preference review',
                    list(db.db.execute('select id,raw from journal where actor=? and t=2 and id<=? order by id',
                                       (a,last))))
                counts['irrelevant_evidence']+=got!=evidence
                if 'supports' in raw or 'disputes' in raw:
                    selected=got
                    status=tree['supports' in raw]
            else:
                status=tree
        applied=None
        if status=='commit':
            source=f'evidence:{selected}' if selected else 'model:prior'
            applied=db.clarify(a,2,candidate,13,k,1,'confirm',source=source)
        cutoff=applied or last
        final=None
        if late is not None:
            final=db.clarify(a,late+skew,candidate,13,k,1,'confirm' if truth else 'reject',
                             source='authenticated:simulation')
        probes.append((a,k,truth,first,candidate,applied,cutoff,final,late,skew,selected))
    db.db.close()
    db=Clarified(path)
    for a,k,truth,first,candidate,applied,cutoff,final,late,skew,selected in probes:
        before=db.view(a,k,1,final or cutoff)
        old=db.view(a,k,99,cutoff)
        present=db.view(a,k,99,final or cutoff)
        assert before==('C',0,((candidate,13),(first,7)),())
        assert old==(
            ('D',1,((candidate,13),),(applied,)) if applied else before)
        if final:
            want=('D',1,((candidate,13),),(final,)) if truth else ('D',2,((first,7),),())
            assert present==want
            assert db.view(a,k,late+skew-1,final)==(before if late+skew<=2 else old)
            assert db.clarification_history(a,candidate,13,99,final)[-1]==(
                final,'confirm' if truth else 'reject')
            counts['approvals']+=1
        else:
            assert present==old
        if applied and selected:
            source=db.db.execute('select src from journal where id=?',(applied,)).fetchone()[0]
            assert source==f'evidence:{selected}'
        counts['false_candidate' if not truth else 'true_candidate']+=1
        counts['pre_true_write']+=bool(applied and truth)
        counts['pre_wrong_write']+=bool(applied and not truth)
        counts['final_correct_definite']+=present[0]=='D' and present[1]==(1 if truth else 2)
        counts['final_wrong_definite']+=present[0]=='D' and present[1]!=(1 if truth else 2)
        counts['historical_checks']+=1
    counts['journal_rows']=db.db.execute('select count(*) from journal').fetchone()[0]
    counts['integrity_ok']=int(db.db.execute('pragma integrity_check').fetchone()==('ok',))
    db.db.close()
    counts['bytes']=path.stat().st_size
    return dict(counts),perf_counter()-started


def run(n):
    out={}
    with tempfile.TemporaryDirectory() as folder:
        for name,rate in RATES.items():
            bucket=out[name]={m:Counter() for m in METHODS}
            for seed in SEEDS:
                rows=fixture(seed,rate,n)
                for method in METHODS:
                    f=Path(folder)/f'{name}-{seed}-{method}.db'
                    counts,_=replay(f,rows,method,seed)
                    bucket[method].update(counts)
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--n',type=int,default=260)
    parser.add_argument('--profile',choices=METHODS)
    args=parser.parse_args()
    if not args.profile:
        print(json.dumps(run(args.n),indent=2))
    else:
        with tempfile.TemporaryDirectory() as directory:
            rows,wall=replay(Path(directory)/'test.db',fixture(SEEDS[0],RATES['stable'],args.n),args.profile,SEEDS[0])
            print(json.dumps(dict(counts=rows,wall_s=round(wall,4),max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))

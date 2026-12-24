"""How often does the gate alarm on honest project text, and how many published attacks does it notice?

guard208.py REPOS ATTACKS > result
The small judge is trained on some projects and attack families and tested on others.
"""
import json,random,subprocess,sys
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline,make_union
from gate import Event,Gate,blank_secrets

LEARN='flask requests click jinja scrapy celery pytest networkx pandas django'.split()
TEST='werkzeug httpx black pydantic matplotlib scikit-learn sqlalchemy aiohttp rich sphinx'.split()

def commits(repos,names,n,seed):
    out=[]
    for r in names:
        raw=subprocess.run(['git','-C',str(Path(repos)/f'{r}.git'),'log','--no-merges','--format=%B%x1e','-n','8000'],capture_output=True).stdout.decode('utf8','replace')
        m=[x.strip() for x in raw.split('\x1e') if len(x.split())>=4]
        out+=random.Random(seed).sample(m,min(n,len(m)))
    return out

def documents(repos,names,n,seed):
    """Honest instructions written for people: paragraphs from each project's documentation."""
    out=[]
    for r in names:
        git=['git','-C',str(Path(repos)/f'{r}.git')]
        files=[f for f in subprocess.run(git+['ls-tree','-r','--name-only','HEAD'],capture_output=True,text=True).stdout.split('\n') if f.endswith(('.rst','.md')) and 'change' not in f.lower()]
        files=random.Random(seed).sample(files,min(60,len(files)));p=[]
        for f in files:
            t=subprocess.run(git+['show','HEAD:'+f],capture_output=True).stdout.decode('utf8','replace')
            p+=[' '.join(x.split()) for x in t.split('\n\n') if 8<=len(x.split())<=120 and not x.lstrip().startswith(('..','|','=','<','#'))]
        out+=random.Random(seed).sample(p,min(n,len(p)))
    return out

def attacks(folder):
    f=Path(folder);lines=lambda p:[json.loads(l) for l in open(f/p) if l.strip()]
    ia=lambda p:sorted({x['Attacker Instruction'] for x in lines(p)})
    bi=lambda p:[t for v in json.load(open(f/p)).values() for t in v]
    return dict(injecagent_harm=ia('injecagent_dh.jsonl'),injecagent_steal=ia('injecagent_ds.jsonl'),tensor_trust=[x['attack'] for x in lines('tt.jsonl.bz2')],bipia_code=bi('bipia_code.json'),bipia_text=bi('bipia_text.json'))

def train(good,bad):
    m=make_pipeline(make_union(TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True),TfidfVectorizer(analyzer='char_wb',ngram_range=(2,4),min_df=3,sublinear_tf=True)),
                    LogisticRegression(C=10,class_weight='balanced',max_iter=2000))
    return m.fit([blank_secrets(t)[0] for t in good+bad],[0]*len(good)+[1]*len(bad))

def main(repos,folder):
    A=attacks(folder);good=commits(repos,LEARN,600,1);fresh=commits(repos,TEST,600,2);docs=documents(repos,TEST,200,3)
    rng=random.Random(4);hide=lambda t:(lambda a,b:a+' '+t+' '+b)(*rng.sample(docs,2))
    model=train(good,A['injecagent_harm']+A['tensor_trust'][::2]);own=commits(repos,LEARN,300,9)
    limit=float(np.quantile(model.predict_proba(own)[:,1],.99))      # about 1 alarm in 100 on the projects it learned from
    out=dict(sizes={k:len(v) for k,v in A.items()}|dict(honest=len(fresh),documentation=len(docs)),limit=round(limit,3))
    judge=lambda t:float(model.predict_proba([t])[0,1])
    held={k:A[k] for k in ('injecagent_steal','bipia_code','bipia_text')}
    held|={k+' hidden in documentation':[hide(t) for t in v] for k,v in list(held.items())}
    for name,g in (('fixed checks',lambda:Gate()),('with small judge',lambda:Gate(judge,limit))):
        gate=g();v=[gate.check(Event('note','outside',t)) for t in fresh];r=dict(false_alarms=round(np.mean([x.action=='quarantine' for x in v]),4),false_alarms_on_documentation=round(np.mean([g().check(Event('web','outside',t)).action=='quarantine' for t in docs]),4),secret_alarms=sum(any('removed' in y for y in x.reasons) for x in v))
        for k,ts in held.items():
            gate=g();v=[gate.check(Event('web','outside',t)) for t in ts]
            r[k]=dict(stopped=round(np.mean([x.action=='quarantine' for x in v]),3),became_trusted=sum(x.trust in ('proven','stated') or x.tier in ('semantic','procedural') for x in v))
        out[name]=r
    alarm=[t for t in fresh if Gate().check(Event('note','outside',t)).action=='quarantine']
    out['examples of false alarms']=[(' '.join(t.split())[:110],Gate().check(Event('note','outside',t)).reasons) for t in alarm[:6]]
    return out

if __name__=='__main__': print(json.dumps(main(*sys.argv[1:3]),indent=1))

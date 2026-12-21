"""Same-context local language model comparison on independent update questions."""
import hashlib,json,re,sys
from collections import Counter
from pathlib import Path

from instruction130 import model,decode,SEED
from long120 import candidates
from reader121 import Extractive,grade,words
from dates124 import typed
from numeric128 import route

DIRECT=('Answer the question using only the given numbered passages. '
        'Use a short answer with no reasoning or citations. If you cannot answer, say UNKNOWN.')
CITE=('Answer only from a passage containing the answer. Output only a JSON object '
      'with answer, ref (a numeric passage ID), and quote (verbatim excerpt from that passage). '
      'The answer must occur in quote. If unsupported output {"answer":"UNKNOWN","ref":0,"quote":""}.')

def sample(data):
    ordered=sorted(data,key=lambda r:hashlib.sha256(
        ('branch120:'+r['question_id']).encode()).digest())[184:]
    candidates=[r for r in ordered if r['question_type']=='knowledge-update'
                and not typed(r['question']) and not route(r['question'])]
    answerable=[r for r in candidates if not r['question_id'].endswith('_abs')][:4]
    unavailable=[r for r in candidates if r['question_id'].endswith('_abs')][:4]
    return answerable+unavailable

def selected(case):
    pool=candidates(case)
    if not pool:return []
    oldest=min(p[1] for p in pool)
    span=max(1.,(max(p[1] for p in pool)-oldest).total_seconds())
    scale=max(p[4] for p in pool)
    return [(sid,text) for sid,_,_,text,_ in sorted(pool,key=lambda r:(
        r[4]+.15*scale*(r[1]-oldest).total_seconds()/span,r[1],r[2]),reverse=True)[:4]]

def ask(llm,prompt,question,docs):
    text=question+'\n\n'+'\n'.join(f'{i}: {t}' for i,(_,t) in enumerate(docs,1))
    ret=llm.create_chat_completion(messages=[dict(role='system',content=prompt),
                                dict(role='user',content=text)],temperature=0,
                                max_tokens=82,seed=SEED)
    return (ret['choices'][0]['message']['content'] or '').strip()

def checked(plan,docs):
    if not isinstance(plan,dict):
        return '',None
    i=plan.get('ref')
    ans=plan.get('answer')
    quote=plan.get('quote')
    if type(i) is not int or not 1<=i<=len(docs) or not isinstance(ans,str) or not isinstance(quote,str):
        return '',None
    sid,text=docs[i-1]
    normalized=lambda s:' '.join(s.split())
    if not ans.strip() or len(quote.split())<3 or normalized(quote) not in normalized(text):
        return '',None
    if not words(ans) or (' '+' '.join(words(ans))+' ') not in (' '+' '.join(words(quote))+' '):
        return '',None
    return ans,sid

def clean(s):
    if re.fullmatch(r'(?:unknown|not enough information|i don.t know)[.!]?',s.strip(),re.I):
        return ''
    return s.strip()

def scores(data,weights,reader_weights):
    llm=model(weights)
    reader=Extractive(reader_weights)
    rows=[]
    for number,case in enumerate(sample(data),1):
        print(f'Case {number}',file=sys.stderr,flush=True)
        question=case['question']
        docs=selected(case)
        unknown=case['question_id'].endswith('_abs')
        direct=clean(ask(llm,DIRECT,question,docs))
        raw=decode(ask(llm,CITE,question,docs))
        answer,sid=checked(raw,docs)
        proposed=clean(raw.get('answer','')) if isinstance(raw,dict) and isinstance(raw.get('answer'),str) else ''
        purported_exact=bool(proposed) and not unknown and bool(grade(proposed,case['answer'])[0])
        ref=raw.get('ref') if isinstance(raw,dict) else None
        valid_ref=type(ref) is int and 1<=ref<=len(docs)
        old,margin=reader.propose(question,docs)
        metrics={}
        for name,value in [('direct',direct),('checked',answer),
                           ('span',old if margin>=20 else '')]:
            exact,f1=(int(not value),float(not value)) if unknown else grade(value,case['answer'])
            metrics[name]=dict(exact=exact,f1=round(f1,6),answered=bool(value),
                   unsupported_unknown=unknown and bool(value))
        rows.append(dict(id=case['question_id'],unknown=unknown,metrics=metrics,
                         proposed=isinstance(raw,dict),valid_ref=valid_ref,
                         proposal_exact=purported_exact,copied_match=bool(answer),checked_gold_session=(
                             sid in case['answer_session_ids'] if sid is not None else False)))
    out={}
    for group in ('all','answerable','unknown'):
        part=[r for r in rows if group=='all' or r['unknown']==(group=='unknown')]
        out[group]={name:{'n':len(part),'exact':sum(r['metrics'][name]['exact'] for r in part),
                    'answered':sum(r['metrics'][name]['answered'] for r in part),
                    'f1':round(sum(r['metrics'][name]['f1'] for r in part)/max(len(part),1),6),
                    'unsupported_unknown':sum(r['metrics'][name]['unsupported_unknown'] for r in part)}
                    for name in ('direct','checked','span')}
    return dict(metrics=out,rows=rows)

if __name__=='__main__':
    corpus=json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(scores(corpus,sys.argv[2],sys.argv[3]),indent=2))

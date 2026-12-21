"""Source-cited dollar arithmetic over a narrow comparison grammar."""
import json,random,re,sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from dates124 import date,options,sorted_cases
from ceiling122 import pick
from operand126 import select

MONEY=re.compile(r'\$\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)\b')
ALT=re.compile(r'[€£¥]|\b(?:eur|cad|aud|inr|yen|euros|pounds|pesos)\b',re.I)
SCOPE=re.compile(r'\b(?:will|would|could|if|quote|might|maybe|not|neither|planned|hypothetical|almost|roughly|about)\b',re.I)

def numeric_query(text):
    q=text.strip().rstrip(' ?')
    for rule in (r'how much more did i .+? in (.+?) compared to (.+)',
                 r'how much more was (.+?) than (.+)',
                 r'how much more did i spend on (.+?) than (.+)'):
        if m:=re.fullmatch(rule,q,re.I):
            if all(1<=len(x.split())<=12 for x in m.groups()):
                return 'delta',*m.groups()
    return None

def amounts(text):
    return [Decimal(m.replace(',','')) for m in MONEY.findall(text)]

def compute(query,docs,method='scoped'):
    if method=='naive':
        all_money=[v for _,text in docs for v in amounts(text)]
        return (max(all_money)-min(all_money),[]) if len(all_money)>=2 else None
    operands=[{},{}]
    for sid,text in docs:
        if not text.startswith('user:'):continue
        for clause in re.split(r'(?<=[.!?])\s+',text):
            a,b=options(query[1:],clause)
            if a==b or max(a,b)<.5 or re.search(ALT,clause) or re.search(SCOPE,clause):
                continue
            values=amounts(clause)
            if len(values)==1:
                operands[int(b>a)].setdefault(values[0],(sid,clause))
    if any(len(side)!=1 for side in operands):return None
    (x,ref1),(y,ref2)=[next(iter(side.items())) for side in operands]
    if x<y and query[0]!='distance':
        return None
    return (abs(x-y) if query[0]=='distance' else x-y),[ref1,ref2]

def natural(data,route=numeric_query):
    results={}
    n=0
    for case in sorted_cases(data,184,500):
        question=route(case['question'])
        if not question:
            continue
        n+=1
        dates={s:date(t) for s,t in zip(case['haystack_session_ids'],case['haystack_dates'],strict=True)
               if date(t)<=date(case['question_date'])}
        abstain=case['question_id'].endswith('_abs')
        ans=str(case['answer']).strip()
        digit=re.fullmatch(r'\$?\s*([\d,]+(?:\.\d{1,2})?)(?: dollars?)?[.!]?',ans,re.I)
        gold=Decimal(digit[1].replace(',','')) if digit and not abstain else None
        gold_sessions=set(case['answer_session_ids'])
        for retriever in ('whole','operand','oracle'):
            docs=pick(case) if retriever=='oracle' else select(case,question,dates,retriever)
            for model in ('naive','scoped'):
                value=compute(question,docs,model)
                matches=sum(s in gold_sessions for s,_ in value[1]) if value else 0
                stats=results.setdefault(retriever+'_'+model,Counter())
                stats.update(n=1,mappable=gold is not None,unknown=abstain,emitted=value is not None,
                    exact=(value is not None and value[0]==gold) if gold is not None else False,
                    unsupported=value is not None and (abstain or matches!=2),
                    correct_abstention=abstain and value is None)
    return dict(typed=n,metrics=results)

def synthetic():
    rng=random.Random(12731)
    q=('delta','alba housing','bex rooms')
    results={}
    for i in range(96):
        b=rng.randint(18,299)
        a=b+rng.randint(1,299)
        kind=('supported','currency','negated','missing')[i%4]
        first=f'user: Alba housing cost ${a}.'
        second=f'user: Bex rooms cost ${b}.'
        if kind=='currency':second=f'user: Bex rooms cost €{b} and my allowance was ${b}.'
        if kind=='negated':second=f'user: Bex rooms did not cost ${b}.'
        if kind=='missing':second=f'user: Bex rooms were comfortable. The parking cost ${b}.'
        docs=[('a',first),('b',second)]
        rng.shuffle(docs)
        gold=a-b if kind=='supported' else None
        for method in ('scoped','naive'):
            value=compute(q,docs,method)
            results.setdefault(method,Counter()).update(n=1,
                exact=(value[0] if value else None)==gold,unsupported=gold is None and value is not None)
    return results

if __name__=='__main__':
    print(json.dumps(dict(synthetic=synthetic(),natural=natural(json.loads(Path(sys.argv[1]).read_text()))),indent=2))

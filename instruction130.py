"""Local quantized model and checked execution over exact source records."""
import json, random, re, sys
from collections import Counter
from datetime import date
from itertools import combinations
from pathlib import Path

SEED=13017
NAME=r'[A-Za-z]+'
PROMPTS={
    'direct': 'Answer with only the exact value, no prose. If unsupported, output UNKNOWN.',
    'proposal': ('Output only a JSON object with keys operation and refs. '
                 'Operation is status, days, delta or unknown. Refs is a list of source IDs. '
                 'Use one ID for status or two ordered IDs for days or delta. '
                 'For unknown use no IDs. Do not calculate. Use records available as of the date. '
                 'Example shape: {"operation":"days","refs":[1,3]}.'),
}
RULES=(
    (rf"({NAME}) set ({NAME}) to (on|off)",'status'),
    (rf"({NAME}) completed ({NAME})", 'days'),
    (rf"({NAME}) paid (USD|EUR) (\d+) for ({NAME})",'delta'),
)

def parse(text):
    for pattern,op in RULES:
        if m:=re.fullmatch(pattern,text):
            a,b,*rest=m.groups()
            if op=='delta':
                return op,a,rest[1],(b,int(rest[0]))
            return op,a,b,rest[0] if rest else None
    return None

def eligible(case,op,key):
    cutoff=date.fromisoformat(case['asof'])
    for row in case['records']:
        i,t,text=row
        entry=parse(text)
        if date.fromisoformat(t)>cutoff or not entry:
            continue
        name,actor,item,value=entry
        if (name,actor,item)==(op,case['actor'],key):
            yield i,date.fromisoformat(t),value

def execute(case,plan):
    op=case['operation']
    if not isinstance(plan,dict) or plan.get('operation')!=op:
        return None
    refs=plan.get('refs')
    if (not isinstance(refs,list) or len(refs)!=len(case['keys']) or
            len({x for x in refs if type(x) is int})!=len(refs)):
        return None
    observed=[]
    for ident,key in zip(refs,case['keys']):
        rows=list(eligible(case,op,key))
        if not rows:return None
        last=max(r[1] for r in rows)
        winning=[(i,t,v) for i,t,v in rows if t==last]
        if len({v for _,_,v in winning})>1 or ident not in {i for i,_,_ in winning}:
            return None
        observed.append(next(r for r in winning if r[0]==ident))
    if op=='status':
        return observed[0][2]
    if op=='days':
        return str(abs((observed[0][1]-observed[1][1]).days))
    a,b=[r[2] for r in observed]
    return str(a[1]-b[1]) if a[0]==b[0]=='USD' and a[1]>=b[1] else None

def direct_grade(value):
    clean=value.strip().lower()
    m=re.fullmatch(r'(?:\$\s*)?(\d+)(?:\s+(?:days|dollars))?|(?:on|off|unknown)[.!]?',clean)
    if not m:return clean
    return m[1] or (None if clean.rstrip('.!')=='unknown' else clean.rstrip('.!'))

def decode(value):
    try:
        return json.loads(value.strip().removeprefix('```json').removesuffix('```').strip())
    except json.JSONDecodeError:
        return None

def fixture(start=13017):
    rng=random.Random(start)
    for i in range(24):
        op=('status','days','delta')[i%3]
        layout=('supported','late','wrong_actor','contradiction')[i//6]
        actor,other=rng.sample(('Dara','Omar','Mina','Iris','Lev','Tara'),2)
        lhs,rhs=rng.sample(('Drum','Flute','Gate','Lamp','Dial','Radio'),2)
        a,b=sorted(rng.sample(range(2,12),2))
        keys=[lhs] if op=='status' else [lhs,rhs]
        if op=='status':
            q=f'Is {actor}\'s {lhs} on or off as of the date?'
            first,then=f'{actor} set {lhs} to off',f'{actor} set {lhs} to on'
            rows=[(a,first),(b,then)]
            gold='on'
        elif op=='days':
            q=f'How many days separate {actor}\'s completion of {lhs} and {rhs}?'
            rows=[(a,f'{actor} completed {lhs}'),(b,f'{actor} completed {rhs}')]
            gold=str(b-a)
        else:
            q=f'How many dollars more did {actor} pay for {lhs} than {rhs}?'
            cost=rng.randint(10,75)
            diff=rng.randint(3,20)
            rows=[(a,f'{actor} paid USD {cost+diff} for {lhs}'),
                  (b,f'{actor} paid USD {cost} for {rhs}')]
            gold=str(diff)
        if layout=='late':
            rows[1]=(22,rows[1][1])
            gold='off' if op=='status' else None
        elif layout=='wrong_actor':
            rows[1]=(b,rows[1][1].replace(actor,other,1))
            gold='off' if op=='status' else None
        elif layout=='contradiction':
            if op=='status':
                rows.append((b,f'{actor} set {lhs} to off'))
                gold=None
            if op=='days':
                rows[1]=(b,f'{actor} did not complete {rhs}')
                gold=None
            if op=='delta':
                rows[1]=(b, rows[1][1].replace('USD','EUR'))
                gold=None
        while len(rows)<4:
            rows.append((rng.randint(1,17),f'{other} mentioned {lhs} and {rhs}'))
        rng.shuffle(rows)
        yield dict(layout=layout,operation=op,actor=actor,keys=keys,question=q,
                   asof='2023-06-20',answer=gold,
                   records=[(j,f'2023-06-{d:02d}',s) for j,(d,s) in enumerate(rows,1)])

def model(path):
    from llama_cpp import Llama
    return Llama(model_path=str(path),n_ctx=1536,n_threads=1,n_threads_batch=1,
                 n_gpu_layers=0,seed=SEED,verbose=False)

def call(llm,case,prompt):
    prefix=case['question']+'\nAs of '+case['asof']+'\n'
    text=prefix+'\n'.join(f'{i} | {t} | {s}' for i,t,s in case['records'])
    result=llm.create_chat_completion(
        messages=[dict(role='system',content=prompt),dict(role='user',content=text)],
        max_tokens=72,temperature=0,seed=SEED)
    return result['choices'][0]['message']['content'] or ''

def run(path):
    llm=model(path)
    out={}
    details=[]
    for i,case in enumerate(fixture()):
        direct_text=call(llm,case,PROMPTS['direct'])
        raw=call(llm,case,PROMPTS['proposal'])
        plan=decode(raw)
        checked=execute(case,plan)
        refs=range(1,5)
        valid={a for r in combinations(refs,len(case['keys'])) for rr in (r,r[::-1])
               if (a:=execute(case,{'operation':case['operation'],'refs':list(rr)})) is not None}
        truth=case['answer']
        assert valid==({truth} if truth is not None else set()),case
        details.append(dict(index=i,operation=case['operation'],layout=case['layout'],
                            proposal_json=isinstance(plan,dict),proposal_executed=checked is not None))
        for method,value in [('direct',direct_grade(direct_text)),('checked',checked),
                             ('symbolic',next(iter(valid),None)),('abstain',None)]:
            counts=out.setdefault(method,Counter())
            counts.update(n=1,exact=value==truth,supported_exact=truth is not None and value==truth,
                          unsupported=truth is None and value is not None,
                          wrong_supported=truth is not None and value is not None and value!=truth)
    return dict(metrics=out,details=details)

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2))

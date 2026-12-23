"""Fresh natural spend aggregates, equal retrieval budget and exact execution."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from long120 import Dense
from numeric127 import amounts
from pointers135 import grade, lexical, rank, seen, windows
from proof_memory import ProofMemory

ROOT=Path(__file__).resolve().parent
ROUTE=re.compile(
    r'how much.*(?:total|altogether|combined|in all)|'
    r'total.*(?:spend|spent|cost|pay|\$)|(?:combined|aggregate) (?:cost|price|spend)|'
    r'how much.*(?:spend|spent|pay|cost).*\band\b',re.I)
MONEY_CONTEXT=re.compile(r'\b(?:spend|spent|cost|paid|pay|purchased|amount|price)\b',re.I)
CLAUSE=re.compile(r'(?<=[.!?])\s+|\s*[;]\s*')
CLAIM=re.compile(r"\b(?:paid|spent|cost|total(?:led|ed)?|came to|set me back|for)\b",re.I)
EXCLUSION=re.compile(r"\b(?:not|didn.t|might|could|would|if|quote|estimated|budget|"
                     r"plan(?:ning|ned)?|about|around|roughly|approximately)\b",re.I)
CLOSURE=re.compile(r"\b(?:that(?:'s| is) (?:all|everything)|"
                   r"(?:the )?(?:complete|full|entire) (?:list|breakdown))\b",re.I)
OTHER_CURRENCY=re.compile(r"[€£¥]|\b(?:CAD|AUD|EUR|GBP|INR|JPY)\b",re.I)

def select(data):
    used=seen()
    for name in ('pointers135','pointers137','anchors138','bridge139'):
        used.update(row['id'] for row in json.loads((ROOT/f'{name}.json').read_text())['rows'])
    for case in sorted(data,key=lambda c:hashlib.sha256(
            ('147:'+c['question_id']).encode()).digest()):
        question=case['question']
        # This is a question-only route. Gold amounts and sessions are
        # never consulted during inclusion or ranking.
        if case['question_id'] not in used and ROUTE.search(question) and MONEY_CONTEXT.search(question):
            yield case

def get_docs(case, model):
    pool=list(windows(case))
    retrieved,_,_=rank(case['question'],pool,model,depths=(1,))
    marked={(sid,i) for sid,turns in zip(case['haystack_session_ids'],case['haystack_sessions'],strict=True)
            if sid in case['answer_session_ids'] for i,t in enumerate(turns) if t.get('has_answer')}
    scores=lexical(case['question'],pool)
    oracle={}
    for i in sorted(range(len(pool)),key=lambda i:(-scores[i],i)):
        row=pool[i]
        if (row.session,row.turn) in marked:
            oracle.setdefault(row.session,row)
    return dict(temporal_bm25=retrieved['temporal1'],dense=retrieved['dense1'],
                fusion=retrieved['rrf1'],marked=list(oracle.values())[:4]),pool

def atoms(rows):
    result={}
    for row in rows:
        if not row.text.startswith('user: '):
            continue
        for sent in CLAUSE.split(row.text[6:]):
            cash=amounts(sent)
            if len(cash)==1 and CLAIM.search(sent) and not (
                    EXCLUSION.search(sent) or OTHER_CURRENCY.search(sent)):
                result[(row.session,row.turn,row.ordinal,sent)]=int(cash[0]*100)
    return result

def evaluate(rows):
    assert len(rows)<=4 and sum(len(r.text.split())-1 for r in rows)<=320
    extracted=atoms(rows)
    # A complete-list phrase adjacent to or inside an 80-word excerpt
    # alone does not certify that the entire list fit in the excerpt.
    # Evidence-only closure requires the cue to occur in the same
    # source turn as all accepted operands, and this is scored as a
    # candidate requiring independent scope adjudication.
    claims=[row for row in rows if row.text.startswith('user: ') and CLOSURE.search(row.text)]
    closed=bool(extracted) and len(claims)==1 and all(
        (s,t)==(claims[0].session,claims[0].turn) for s,t,_,_ in extracted)
    return execute(extracted,closed),execute(extracted,bool(extracted)), [
        [s,t,offset,value,hashlib.sha256(sentence.encode()).hexdigest()]
        for (s,t,offset,sentence),value in extracted.items()]

def execute(extracted,closed):
    m=ProofMemory(':memory:')
    try:
        ids=[str(i) for i in range(len(extracted))]
        events=[('user','query',key,1,value) for key,value in zip(ids,extracted.values())]
        if closed:
            events.append(('user','query','',1,ids))
        m.append(events)
        p=m.total('user','query')
        return dict(value=p.value,reason=p.reason)
    finally:
        m.close()

def gold(case):
    text=str(case['answer']).strip()
    m=re.fullmatch(r'\$?\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)(?:\s+dollars?)?[.!]?',text,re.I)
    cash=amounts('$'+m[1]) if m else []
    return int(cash[0]*100) if cash and not case['question_id'].endswith('_abs') else None

def run(data,model):
    output=[]
    for case in select(data):
        methods,pool=get_docs(case,model)
        ceiling,marks=grade(case,methods,pool)
        result={}
        expected=gold(case)
        for method,rows in methods.items():
            bounded,naive,parsed=evaluate(rows)
            result[method]=dict(evidence_only=bounded,forced_closure=naive,
                                marked=marks[method],parsed=parsed,
                                refs=[[r.session,r.turn,r.ordinal] for r in rows])
        output.append(dict(id=case['question_id'],unknown=case['question_id'].endswith('_abs'),
                           gold=expected,ceiling=ceiling,methods=result))
    return output

if __name__=='__main__':
    import sys
    data=json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(run(data,Dense(sys.argv[2])),indent=2))

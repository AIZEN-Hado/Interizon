"""Diagnose proposal failure with supplied operation, explicit keys, short output."""
import json,re,sys
from collections import Counter
from itertools import islice

from instruction130 import call,model,fixture,PROMPTS,decode,execute

TARGET=('Return only the eligible evidence IDs in order, separated by spaces, '
        'or NONE if there is insufficient evidence. No other text. '
        'Use the latest matching record on or before the as-of date for each key. '
        'Never use another person\'s record, incompatible currencies or contradictory status.')

def run(path):
    llm=model(path)
    out={}
    detail=[]
    for i,case in enumerate(islice(fixture(13217),6)):
        item=', then '.join(case['keys'])
        specialized=dict(case,question=(f"Operation: {case['operation']}. Actor: {case['actor']}. "
                              f"Select one source record per key: {item}."))
        result=call(llm,case,PROMPTS['proposal'])
        first=decode(result)
        result=call(llm,specialized,TARGET)
        refs=list(map(int,result.split())) if re.fullmatch(r'[1-4](?: [1-4])?',result.strip()) else []
        second={'operation':case['operation'],'refs':refs}
        trial={}
        for name,plan in [('json',first),('pointer',second)]:
            decoded=isinstance(plan,dict)
            operation_ok=decoded and plan.get('operation')==case['operation']
            picked=plan.get('refs') if decoded else None
            width_ok=isinstance(picked,list) and len(picked)==len(case['keys'])
            exact=execute(case,plan)==case['answer']
            out.setdefault(name,Counter()).update(n=1,decoded=decoded,operation_ok=operation_ok,
                                                  width_ok=width_ok,exact=exact)
            trial[name]=dict(decoded=decoded,operation_ok=operation_ok,width_ok=width_ok,exact=exact)
        detail.append(dict(index=i,operation=case['operation'],results=trial))
    return dict(metrics=out,rows=detail)
if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),indent=2))

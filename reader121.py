"""Shared local extractive reader and answer-level scoring."""
import json,re,sys
from collections import Counter
from pathlib import Path
import numpy as np
from long120 import Dense,partition,ranks

class Extractive(Dense):
    def __init__(self,folder):
        super().__init__(folder)
        self.tokenizer.enable_truncation(max_length=256,strategy="only_second")

    def propose(self,question,windows):
        if not windows:
            return '',float('-inf')
        tokens=self.tokenizer.encode_batch([(question,text) for _,text in windows])
        ids=np.array([x.ids for x in tokens],dtype=np.int64)
        mask=np.array([x.attention_mask for x in tokens],dtype=np.int64)
        known=dict(input_ids=ids,attention_mask=mask,token_type_ids=np.zeros_like(ids))
        outputs=dict(zip([x.name for x in self.model.get_outputs()],
                         self.model.run(None,{k:known[k] for k in self.inputs})))
        best=('',float('-inf'))
        for (_,text),tok,start,end in zip(windows,tokens,outputs['start_logits'],outputs['end_logits']):
            sep=tok.sequence_ids
            allowed=[i for i,s in enumerate(sep) if s==1 and tok.offsets[i][1]>tok.offsets[i][0]]
            null=float(start[0]+end[0])
            for i in allowed:
                for j in range(i,min(i+24,len(sep))):
                    if sep[j]!=1:
                        break
                    score=float(start[i]+end[j])-null
                    if score>best[1]:
                        best=text[tok.offsets[i][0]:tok.offsets[j][1]].strip(),score
        return best

def words(text):
    return [w for w in re.findall(r"\w+",str(text).casefold()) if w not in ('a','an','the')]

def grade(pred,gold):
    p,g=words(pred),words(gold)
    n=sum((Counter(p)&Counter(g)).values())
    return int(p==g),2*n/(len(p)+len(g)) if p and g else float(p==g)

def outcome(pred,s,threshold,gold,unknown):
    if s<threshold:
        pred=''
    exact,f1=(int(not pred),float(not pred)) if unknown else grade(pred,gold)
    return dict(exact=exact,f1=round(f1,6),no_answer=int(not pred),
                answered_unknown=int(unknown and bool(pred)))

def score(data,dense,reader,ranker=ranks):
    predictions={}
    for split,cases in partition(data).items():
        predictions[split]=[]
        for case in cases:
            ranked=ranker(case,dense)
            preds={name:reader.propose(case['question'],docs) for name,docs in ranked.items()}
            multi_gold=set(case['answer_session_ids'])
            # Gold session membership is used only for diagnostics after prediction.
            covers={name:len(multi_gold & {sid for sid,_ in docs})
                    for name,docs in ranked.items()}
            predictions[split].append((case,preds,covers))
    return predictions

def evaluate(predictions, threshold=None):
    def group(case):
        return 'abstention' if case['question_id'].endswith('_abs') else case['question_type']
    if threshold is None:
        options=(-10.,-5.,0.,2.,4.,6.,8.,10.,14.,20.)
        dev=predictions['dev']
        threshold=max(options,key=lambda v:(np.mean([
            outcome(*pred['temporal'],v,case['answer'],group(case)=='abstention')['f1']
            for case,pred,_ in dev]),v))
    out=[]
    for case,pred,covers in predictions['test']:
        kind=group(case)
        row=dict(id=case['question_id'],group=kind,metrics={})
        for name,value in pred.items():
            result=outcome(*value,threshold,case['answer'],kind=='abstention')
            result['full_evidence']=int(covers[name]==len(set(case['answer_session_ids'])))
            result['literal_span']=int(bool(words(value[0])) and words(value[0])==words(case['answer']))
            row['metrics'][name]=result
        out.append(row)
    result={}
    for category in sorted({r['group'] for r in out}|{'overall'}):
        rows=[r['metrics'] for r in out if category=='overall' or category==r['group']]
        result[category]={name:{'n':len(rows),'exact':sum(r[name]['exact'] for r in rows),
            'f1':round(float(np.mean([r[name]['f1'] for r in rows])),6),
            'no_answer':sum(r[name]['no_answer'] for r in rows),
            'answered_unknown':sum(r[name]['answered_unknown'] for r in rows),
            'full_evidence':sum(r[name]['full_evidence'] for r in rows),
            'extractive_exact_before_abstain':sum(r[name]['literal_span'] for r in rows)}
            for name in rows[0]}
    return dict(threshold=threshold,metrics=result,rows=out)

if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(evaluate(score(data,Dense(sys.argv[2]),Extractive(sys.argv[3]))),indent=2))

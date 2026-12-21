"""Private, CPU-only LongMemEval evidence benchmark."""
import hashlib
import json
import re
from collections import Counter
from datetime import datetime
from math import log
from pathlib import Path
import sys
import numpy as np

SEED=120
CAP=4
FORM="%Y/%m/%d (%a) %H:%M"

def date(s):
    return datetime.strptime(s,FORM)

def partition(rows):
    ordered=sorted(rows,key=lambda x:hashlib.sha256(
        ("branch120:"+x["question_id"]).encode()).digest())
    return {"dev":ordered[:24],"test":ordered[24:120]}

def terms(s):
    return re.findall(r"\w+",s.casefold())

def candidates(case,query_text=None):
    query=set(terms(case["question"] if query_text is None else query_text))
    cutoff=date(case["question_date"])
    windows=[]
    for i,(sid,ts,turns) in enumerate(zip(case["haystack_session_ids"],
                    case["haystack_dates"],case["haystack_sessions"],strict=True)):
        stamp=date(ts)
        if stamp>cutoff:
            continue
        for turn in turns:
            words=turn["content"].split()
            for j in range(0,len(words),56):
                text=turn["role"]+": "+" ".join(words[j:j+80])
                windows.append((sid,stamp,i,text,Counter(terms(text))))
                if j+80>=len(words):
                    break
    if not windows:
        return []
    average=sum(sum(c.values()) for *_,c in windows)/len(windows)
    idf={term:log((len(windows)+1)/(sum(term in w[-1] for w in windows)+.5))
         for term in query}
    selected={}
    for sid,stamp,i,text,counts in windows:
        norm=1.2*(.25+.75*sum(counts.values())/average)
        value=sum(idf[q]*2.2*counts[q]/(counts[q]+norm) for q in query if q in counts)
        row=(sid,stamp,i,text,value)
        if sid not in selected or value>selected[sid][4]:
            selected[sid]=row
    return list(selected.values())

class Dense:
    def __init__(self,folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        folder=Path(folder)
        opt=ort.SessionOptions()
        opt.intra_op_num_threads=1
        opt.inter_op_num_threads=1
        self.model=ort.InferenceSession(str(folder/'model.onnx'),opt,providers=['CPUExecutionProvider'])
        self.tokenizer=Tokenizer.from_file(str(folder/'tokenizer.json'))
        self.tokenizer.enable_truncation(max_length=128)
        self.tokenizer.enable_padding()
        self.inputs={item.name for item in self.model.get_inputs()}

    def embed(self,texts):
        result=[]
        for k in range(0,len(texts),16):
            tokens=self.tokenizer.encode_batch(texts[k:k+16])
            ids=np.array([x.ids for x in tokens],dtype=np.int64)
            mask=np.array([x.attention_mask for x in tokens],dtype=np.int64)
            known=dict(input_ids=ids,attention_mask=mask,
                       token_type_ids=np.zeros_like(ids))
            hidden=self.model.run(None,{key:known[key] for key in self.inputs})[0]
            vector=(hidden*mask[:,:,None]).sum(axis=1)/mask.sum(axis=1,keepdims=True)
            result.extend(vector/np.maximum(np.linalg.norm(vector,axis=1,keepdims=True),1e-12))
        return np.asarray(result)

def ranks(case,dense):
    pool=candidates(case)
    if not pool:
        return {name:[] for name in ("recency","bm25","temporal","dense")}
    ceiling=max(x[4] for x in pool)
    span=(max(r[1] for r in pool)-min(r[1] for r in pool)).total_seconds()
    oldest=min(r[1] for r in pool)
    emb=dense.embed([case["question"]]+[r[3] for r in pool])
    slots={
        "recency":[0.]*len(pool),
        "bm25":[r[4] for r in pool],
        "temporal":[r[4]+.15*ceiling*(r[1]-oldest).total_seconds()/max(span,1) for r in pool],
        "dense":(emb[1:] @ emb[0]).tolist(),
    }
    return {name:[(pool[i][0],pool[i][3]) for i in sorted(range(len(pool)),
                key=lambda i:(values[i],pool[i][1],pool[i][2]),reverse=True)[:CAP]]
            for name,values in slots.items()}

def run(data,weightdir):
    dense=Dense(weightdir)
    rows=[]
    for split,cases in partition(data).items():
        for case in cases:
            selected=ranks(case,dense)
            gold=set(case["answer_session_ids"])
            group="abstention" if case["question_id"].endswith("_abs") else case["question_type"]
            rows.append(dict(split=split,id=case["question_id"],group=group,
                        n_gold=len(gold),hits={name:len(gold & {x[0] for x in docs})
                                              for name,docs in selected.items()}))
    return rows

def summary(rows):
    method=tuple(rows[0]['hits'])
    out={}
    for group in sorted({r["group"] for r in rows}|{"overall"}):
        selected=[r for r in rows if r["split"]=="test" and r["n_gold"] and
                  r["group"]!="abstention" and (group=="overall" or r["group"]==group)]
        n=len(selected)
        if not n:
            continue
        full=np.array([[r['hits'][m]==r["n_gold"] for m in method] for r in selected],dtype=float)
        rng=np.random.default_rng(SEED)
        sample=rng.integers(0,n,size=(10000,n))
        delta=full[:,method.index('dense')]-full[:,method.index('temporal')]
        out[group]={m:dict(n=n,full=int(full[:,i].sum()),
                      hit=sum(r['hits'][m]>0 for r in selected),
                      recall=round(float(np.mean([r["hits"][m]/r["n_gold"] for r in selected])),6))
                    for i,m in enumerate(method)}
        out[group]['dense_minus_temporal_full_pp_ci']=np.round(
            np.percentile(100*delta[sample].mean(axis=1),[2.5,97.5]),3).tolist()
    return out

if __name__=="__main__":
    data=json.loads(Path(sys.argv[1]).read_text())
    assert len(data)==500 and len({r["question_id"] for r in data})==500
    rows=run(data,sys.argv[2])
    print(json.dumps(dict(metrics=summary(rows),rows=rows),indent=2))

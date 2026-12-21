"""Run candidate extraction through journal replay and score exact frames."""
import json,sys,tempfile
from pathlib import Path
from pref_sample import sample
from preference import PreferenceLedger,RevisedLedger,ClauseLedger
from branch import POS,NEG
def evaluate(path,split,version="v1"):
    cls={'v3':ClauseLedger,"v1":PreferenceLedger,"v2":RevisedLedger}[version]
    fresh=split in ('fresh','next')
    data=sample(path,fresh)
    assert len(data)==(1322 if fresh else 360)
    indices={'next':range(200,400),"fresh":range(200),'dev':range(200),'audit':range(200,360)}[split]
    labels=json.loads(Path('pref_fresh.json' if fresh else 'pref_gold.json').read_text())
    gold={}
    pred={}
    with tempfile.TemporaryDirectory() as d:
        for c in sorted({r[0] for r in data}):
            file=str(Path(d)/c)
            db=cls(file)
            for i in indices:
                conv,turn,j,actor,text=data[i]
                if conv!=c:continue
                if str(i) in labels:
                    val=labels[str(i)]
                    gold[i]=(('pref',actor,val.lstrip('!')),NEG if val.startswith('!') else POS)
                db.write_memory(text,actor,i,src=f'{turn}/{j}')
            db.db.close()
            db=cls(file)
            for key,history in db.times.items():
                for i,b in history:
                    assert db.query_memory(key,i)[0]==b
                    pred[i]=(key,b)
            db.db.close()
    assert len(gold)=={'next':26,'fresh':27,'dev':22,'audit':13}[split]
    correct=pred.items() & gold.items()
    return dict(version=version,split=split,n=len(indices),gold=len(gold),predicted=len(pred),tp=len(correct),
                fp=sorted(i for i in pred if pred[i]!=gold.get(i)),
                fn=sorted(i for i in gold if gold[i]!=pred.get(i)),
                precision=len(correct)/max(1,len(pred)),recall=len(correct)/max(1,len(gold)))
if __name__=='__main__':
    print(json.dumps(evaluate(*sys.argv[1:])))

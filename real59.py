from suffix56 import *
from binding58 import Bound,dedup
from pref_sample import sample
import sys
def run(path):
    labels=json.loads(Path('gold59.json').read_text())
    assert labels and all(1000<=int(i)<1160 for i in labels)
    data=sample(path,True)
    scores={}
    for mode in ['bilateral','intersect','provisional']:
        db=Bound(':memory:',mode)
        judges2={'factor':dedup,'word':learned(False,.5)} if mode=='provisional' else {}
        for i in range(1000,1160):
            c,turn,n,a,s=data[i]
            idx=db.add(a,i,f'{c}/{turn}/{n}',s)
            db.db.row_factory=None
            k=db.db.execute('select target from journal where id=?',(idx,)).fetchone()[0]
            rows=[e for e in db.evidence(a,k,i,idx) if e['ingestion']==idx]
            y=labels.get(str(i))
            answers={mode:(rows[0]['tier'],rows[0]['sign']) if rows else ('U',0)}
            for name,fn in judges2.items():answers[name]=resolve(rows,fn)[:2]
            for name,(state,sign) in answers.items():
                d=scores.setdefault(name,dict(gold=len(labels),D_hit=[],D_wrong=[],P_hit=[],P_wrong=[],repeat=[]))
                if rows and len(re.findall(re.escape(k),s,re.I))>1:d['repeat'].append(i)
                if state in ['D','P']:
                    hit=y and k==y.lstrip('!') and sign==(2 if y.startswith('!') else 1)
                    d[state+('_hit' if hit else '_wrong')].append(i)
        db.db.close()
    return scores
if __name__=='__main__':print(json.dumps(run(sys.argv[1])))

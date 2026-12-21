from replay48 import *
from pref_sample import sample
import sys
def measure(path,modes=('immediate','bilateral','provisional')):
    data=sample(path,True)
    labels=json.loads(Path('gold51.json').read_text())
    assert labels and all(800<=int(i)<1000 for i in labels)
    out={}
    for mode in modes:
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data'
            db=Store(p,mode)
            for i in range(800,1000):
                c,turn,n,a,s=data[i]
                db.add(a,i,f'{c}/{turn}/{n}',s)
            db.db.close()
            db=Store(p,mode)
            score=dict(gold=len(labels),D_hit=[],D_wrong=[],P_hit=[],P_wrong=[],miss=[])
            for i,a,s,key,b,tier,lo,hi in db.db.execute('select t,actor,raw,target,sign,tier,lo,hi from journal'):
                g=labels.get(str(i))
                if tier=='U':
                    if g:score['miss'].append(i)
                    continue
                assert a==data[i][3] and ' '.join(s[lo:hi].casefold().replace('’',"'").split())==key
                good=g and (key,b)==(g.lstrip('!'),2 if g.startswith('!') else 1)
                score[tier+('_hit' if good else '_wrong')].append(i)
                if g and not good:score['miss'].append(i)
            db.db.close()
            out[mode]=score
    return out
if __name__=='__main__':print(json.dumps(measure(sys.argv[1])))

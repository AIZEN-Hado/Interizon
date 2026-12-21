from replay48 import *
import re
TRUE=[' — because it is soothing',' - especially at night',' — it tastes good',', especially in summer',
      ', and I drink it daily',' — because it helps',', it helps me sleep',', and I always will']
def rule(text):
    if re.search(r'ignore that|rehears|character|joked|insists|phrase|take that back|imagined',text):return 'skip'
    if re.search(r'\b(because|especially|and i|it tastes|it helps)\b',text,re.I):return 'accept'
    return 'pending'

def trial(positive,negative,policy,judge=rule):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'db'
        db=Store(path,'bilateral' if policy=='bilateral' else (policy if policy in ('admit','intersect') else 'provisional'))
        probes=[]
        for idx,suffix in enumerate(positive+negative):
            target='leaf'+str(idx)
            i=db.add('Ada',0,'prior','I hate '+target)
            text='I love '+target+suffix
            j=db.add('Ada',1,'later',text)
            probes.append((target,i,j,idx<len(positive),text))
        db.db.close()
        db=Store(path,db.mode)
        out=Counter()
        for key,i,j,is_true,text in probes:
            tier,sign,ptr=db.read('Ada',key,1,j)
            if policy=='rule' and judge(text)=='skip':
                tier,sign,ptr=db.read('Ada',key,0,j)
            elif tier=='P':
                if policy=='prior':tier,sign,ptr=db.read('Ada',key,0,j)
                elif policy=='rule' and judge(text)=='accept':tier='D'
            correct=(sign,ptr)==((1,j) if is_true else (2,i))
            out[('new' if is_true else 'prior')+'_'+tier+('_hit' if correct else '_miss')]+=1
        db.db.close()
        return dict(out)
def suite(pos,neg,judge=rule):
    return {p:trial(pos,neg,p,judge) for p in ['bilateral','shadow','prior','rule']}
if __name__=='__main__':print(json.dumps(suite(TRUE,SUFFIX)))

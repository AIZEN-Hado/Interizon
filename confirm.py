"""One actor per stream. Per-instance pending state rebuilt in insertion order."""
import re,json,tempfile
from pathlib import Path
from bilateral import bilateral
from branch import Ledger,U,POS,NEG

class Confirm(Ledger):
    def __init__(self,path,mode):
        self.mode=mode
        self.open=set()
        self.support={}
        super().__init__(path)

    def encoder(self,text,actor,t,pol=None,src='self'):
        x=bilateral(text,actor,t,pol,src)
        if not x or re.search('—| – | - ',text):return None
        k,b=x
        if self.mode=='immediate' or k in self.open:return x
        if self.mode=='closed':return None
        form=text.casefold().split()[1]
        old=self.support.get(k)
        if old and old[0]==b and old[1]!=src and (self.mode=='source' or old[2]!=form):
            self.open.add(k)
            del self.support[k]
            return x
        self.support[k]=(b,src,form)
        return None

def run(mode):
    metrics={}
    with tempfile.TemporaryDirectory() as d:
        path=str(Path(d)/'journal')
        db=Confirm(path,mode)
        checks=[]
        for case in ['singleton','true_copy','true_varied','bad_copy','bad_varied','same_source']:
            r=metrics[case]=dict(n=40,admitted=0,correct_updates=0)
            for j in range(40):
                obj=f'{case}{j}'
                bad=case.startswith('bad')
                tail=' in the story I am writing' if bad else ''
                k=('pref','Ada',(obj+tail).casefold())
                first=db.write_memory('I love '+obj+tail,'Ada',1,src='a')
                checks.append((k,first,db.query_memory(k,known=first)))
                if case!='singleton':
                    v='like' if case.endswith('varied') or case=='same_source' else 'love'
                    second=db.write_memory('I '+v+' '+obj+tail,'Ada',2,src='a' if case=='same_source' else 'b')
                    checks.append((k,second,db.query_memory(k,known=second)))
                r['admitted']+=db.query_memory(k)[0]==POS
                if not bad:
                    last=db.write_memory('I hate '+obj,'Ada',3,src='c')
                    r['correct_updates']+=db.query_memory(k)==(NEG,[last])
                    checks.append((k,last,db.query_memory(k,known=last)))
            if bad:del r['correct_updates']
        db.db.close()
        db=Confirm(path,mode)
        for k,i,expected in checks:assert db.query_memory(k,known=i)==expected
        db.db.close()
    return metrics
def study():return {m:run(m) for m in ('immediate','closed','source','diverse')}
if __name__=='__main__':print(json.dumps(study()))

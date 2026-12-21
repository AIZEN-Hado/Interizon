import json,re
from perturb import bilateral,UNSEEN,audit
def guarded(closed,tail):
    seen=set()
    def encoder(text,actor,t,pol=None,src='self'):
        x=bilateral(text,actor,t,pol,src)
        if not x:return None
        if src=='trusted':seen.add(x[0])
        if closed and x[0] not in seen:return None
        if tail and re.search(r'—| – | - ',text):return None
        return x
    return encoder
def study():
    return {f'prior={p},closed={c},tail={t}':audit(guarded(c,t),UNSEEN,p)
            for p in [False,True] for c in [False,True] for t in [False,True]}
if __name__=='__main__':print(json.dumps(study()))

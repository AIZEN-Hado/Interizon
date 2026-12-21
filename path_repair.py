import math
from collections import Counter,defaultdict
from noisy import sweep,raw
from reconcile import reconcile

def repair(t,expand=False,penalty=2.5):
    counts=defaultdict(Counter)
    for x,p,_,y in t: counts[p][x^y]+=1
    # One path score per possible reading. Backtrack after processing the trace.
    score={t[0][0]:0}
    parents=[]
    for i,(_,p,a,y) in enumerate(t):
        candidates={y}
        if i+1<len(t): candidates.add(t[i+1][0])
        best={z:max((v+math.log(.25+counts[p][x^z]),x) for x,v in score.items())
              for z in candidates}
        if expand and i+1<len(t):
            alternatives={v^(1<<b) for v in candidates for b in range(6)}-candidates
            for z in alternatives:
                best[z]=max((v+math.log(.25+counts[p][x^z])-penalty,x) for x,v in score.items())
        score={z:v for z,(v,x) in best.items()}
        parents.append({z:x for z,(v,x) in best.items()})
    path=[t[-1][-1]]
    for parent in reversed(parents): path.append(parent[path[-1]])
    path.reverse()
    return [(path[i],p,a,path[i+1]) for i,(_,p,a,_) in enumerate(t)]

if __name__=='__main__':
    sweep(5301,20,[('raw','guided',raw),('global','guided',reconcile),
          ('path','guided',repair),('balanced','balanced',repair)],['independent','shared'])

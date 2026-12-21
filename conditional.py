"""State-conditioned effect induction. Compare with shallow decision trees."""
from collections import Counter,defaultdict
from multistep import Model
from sklearn.tree import DecisionTreeClassifier

class Conditional:
    def __init__(self,mode,depth=2):
        self.depth=depth
        self.mode=mode
    def learn(self,trace):
        self.lookup={}
        groups=defaultdict(list)
        for s,p,a,y in trace: groups[p if self.mode!='current_tree' else a].append((s,s^y))
        for key,rows in groups.items():
            if self.mode=='rule':
                self.lookup[key]=self.rule(rows,self.depth)
            else:
                tree=DecisionTreeClassifier(max_depth=self.depth,random_state=7)
                tree.fit([self.bits(s) for s,d in rows],[d for s,d in rows])
                self.lookup[key]=tree.predict([self.bits(i) for i in range(64)]).tolist()
    @staticmethod
    def bits(s): return [(s>>b)&1 for b in range(6)]
    @staticmethod
    def rule(rows,depth=2):
        # Pick the smallest mask with low residual error. Unseen bins back off to mode.
        majority=Counter(d for s,d in rows).most_common(1)[0][0]
        best=float('inf')
        for mask in range(64):
            if mask.bit_count()>depth: continue
            bins=defaultdict(Counter)
            for s,d in rows: bins[s&mask][d]+=1
            score=len(rows)-sum(max(c.values()) for c in bins.values())+.5*(2**mask.bit_count()-1)
            if score<best:
                best=score
                winner=mask
                table={k:c.most_common(1)[0][0] for k,c in bins.items()}
        return [table.get(i&winner,majority) for i in range(64)]
    def __call__(self,s,p,a):
        t=self.lookup.get(a if self.mode=='current_tree' else p)
        return None if t is None else s^t[s]

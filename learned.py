"""Follow-up after inspecting pilot errors. No pretrained weights.
Learn role ordering from sparse grammatical features, with a closed lexicon.
"""
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
import re,json
from eval_grounding import train,dataset,evaluate,ROWS,NAMES

class Roles:
    def __init__(self, repair=True):
        self.repair=repair
        self.g=train()
        self.vec=DictVectorizer()
        patterns=[
          ("ada {v} ben",0),("ada did not {base} ben",0),
          ("ben was {v} by ada",1),("ben, whom ada {v}, left",1),
          ("ben, ada once {v} them",1),("ben has been {v} by ada",1),
          ("ada, who {v} ben, left",0),("ada never {v} ben",0)]
        train_rows=[(self.extract(t.format(v=v,base=base))[0],y)
                    for base,v,_ in ROWS for t,y in patterns]
        features,y=zip(*train_rows)
        self.model=LogisticRegression().fit(self.vec.fit_transform(features),y)

    def extract(self,text):
        normalized=text.lower().replace("’", "'").replace("n't", " not")
        w=re.findall("[a-z]+",normalized)
        if "?" in text or set(w)&{"maybe","if","whether","might","allegedly"}:
            return None
        names=[(i,x) for i,x in enumerate(w) if x in NAMES]
        if len(names)!=2: return None
        (i,a),(j,b)=names
        verbs=[(i,self.g.lexicon[x]) for i,x in enumerate(w) if x in self.g.lexicon]
        if not verbs and self.repair:
            for k,x in enumerate(w):
                if x in NAMES: continue
                matches={p for v,p in self.g.lexicon.items()
                         if len(x)==len(v) and sum(u!=t for u,t in zip(x,v))==1}
                if len(matches)==1: verbs.append((k,matches.pop()))
        if len(verbs)!=1: return None
        k,p=verbs[0]
        if k<i: return None
        f={"verb_after_both":k>j,"by_agent":"by" in w[k+1:j],
           "passive_aux":bool(set(w[i+1:k])&{"was","been","were","got"}),
           "relative":"whom" in w[:k]}
        return f,p,a,b,not bool(set(w[:k])&{"not","never"})

    def parse(self,text):
        row=self.extract(text)
        if not row:return None
        f,p,a,b,sign=row
        prob=self.model.predict_proba(self.vec.transform([f]))[0,1]
        if .2<prob<.8:return None
        return (p,b,a,sign) if prob>=.8 else (p,a,b,sign)

if __name__=="__main__":
    model=Roles()
    print(json.dumps(evaluate(model.parse,dataset()),indent=2))

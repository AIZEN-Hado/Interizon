from conflict55 import *
from shift50 import POS,NEG
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from functools import lru_cache

def model(table,char):
    rows=[x for x in table if x]
    vec=TfidfVectorizer(analyzer='char' if char else 'word',ngram_range=(2,4) if char else (1,1))
    clf=LogisticRegression(C=4,random_state=55,solver='liblinear').fit(vec.fit_transform(rows),[table[x] for x in rows])
    @lru_cache(None)
    def predict(x):
        if x in table:return float(table[x])
        return clf.predict_proba(vec.transform([x]))[0,1]
    return predict

def learned(char,cut):
    a,b=model(left,char),model(right,char)
    def judge(e):
        l,r=fields(e)
        p=min(a(l),b(r))
        if p>=cut:return True
        if p<=1-cut:return False
        return None
    return judge

def judges():
    return dict(factor=decide,word=learned(False,.5),char=learned(True,.5),guarded=learned(True,.6))
if __name__=='__main__':print(json.dumps(bench(list(cases(yes=POS,no=NEG)),judges())))

"""Exploratory: re-score 200 with the answer rates pooled from 199 and 203."""
import json
import pickle
import sys

from channel200 import *
P=json.load(open('replicate203.json'))['with_199'];c,cl,cu=P['caught_next'];r,rl,ru=P['repeated']
m,D=pickle.load(open(sys.argv[1],'rb'))
A={'never':('never',1,1,0),'confirm':('confirm',c,r,0),'agree':('agree',c,r,.5),'confirm, kindest limit':('confirm',cu,rl,1),'agree, harshest limit':('agree',cu,rl,1)}
T={k:table(D,m,*v) for k,v in A.items()}
print(json.dumps(dict(catch=[c,cl,cu],repeat=[r,rl,ru],arms={k:rates(v) for k,v in T.items()},contrasts={f'{a} - {b}: {x}':contrast(T[a],T[b],FIELDS.index(x)) for a,b in[('confirm','never'),('agree','never'),('agree','confirm'),('agree, harshest limit','confirm, kindest limit')] for x in('exact','false_memory')}),indent=1))

"""On a mismatch, ask once more and keep what two of three sources agree on.

`same` is the chance that a caller simply repeats the first answer, mistakes
included, so the second answer is not assumed independent of the first.
"Strict" lets the second answer count only when it matches the agent's proposal:
one person saying a thing twice is still one origin.
"""
import json
import pickle
import sys

from channel200 import CATCH,HIGH,LOW,REPEAT,contrast,rates,table
from grounding195 import FIELDS
from transfer196 import ASK

CUT=ASK['ask_proposal'][1]
ARMS={'never':('never',1,1,0),'confirm':('confirm',CATCH,REPEAT,0),'open':('open',CATCH,REPEAT,.5),
      'agree':('agree',CATCH,REPEAT,.5),'recheck':('recheck',CATCH,REPEAT,.5,CUT,.5),
      'strict':('strict',CATCH,REPEAT,.5,CUT,.5),'recheck, independent':('recheck',CATCH,REPEAT,.5,CUT,0),
      'recheck, stubborn':('recheck',CATCH,REPEAT,.5,CUT,1),
      'worst agree':('agree',HIGH,LOW,1),'worst recheck':('recheck',HIGH,LOW,1,CUT,1),
      'worst strict':('strict',HIGH,LOW,1,CUT,.5)}

def run(path):
    model,data=pickle.load(open(path,'rb'))
    tables={k:table(data,model,*v) for k,v in ARMS.items()}
    # Spend the same number of questions on more claims instead of second looks.
    budget=tables['recheck'][:,-1].sum()
    lo,hi=0.,CUT
    for _ in range(9):
        cut=(lo+hi)/2
        trial=table(data,model,'agree',CATCH,REPEAT,.5,cut)
        lo,hi=(cut,hi) if trial[:,-1].sum()>budget else (lo,cut)
    tables['agree, same budget']=table(data,model,'agree',CATCH,REPEAT,.5,hi)
    pairs=[('recheck','never'),('recheck','agree'),('recheck','agree, same budget'),('recheck','open'),
           ('recheck','confirm'),('strict','agree'),('strict','agree, same budget'),
           ('strict','confirm'),('strict','recheck'),('worst strict','worst agree'),('worst recheck','worst agree')]
    return dict(dialogues=len(data),budget_cut=hi,arms={k:rates(v) for k,v in tables.items()},
                contrasts={f'{a} - {b}: {c}':contrast(tables[a],tables[b],FIELDS.index(c))
                           for a,b in pairs for c in ('exact','false_memory')})

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),indent=1))

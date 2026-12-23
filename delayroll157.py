"""Select a delay model using held-out multi-response state changes."""
from collections import Counter
import json
import numpy as np

from delaypreq155 import METHODS,fits,world
from delaysplit143 import response

SEEDS=range(15701,15733)
WIDTHS=(2,4)
HOLDOUT=8

def roll_select(bank,actions,obs,final):
    features=response(actions)
    result={}
    for width in WIDTHS:
        losses=Counter(dict.fromkeys(METHODS,0))
        exact=Counter(dict.fromkeys(METHODS,0))
        for start in range(len(actions)-HOLDOUT,len(actions)-width+1):
            stop=start+width
            actual=np.bitwise_xor.reduce(obs[start:stop],axis=0)
            # The issue stream is precommitted. Fit only past responses.
            for name,(fit,_) in fits(bank,actions[:start],obs[:start]).items():
                predicted=np.bitwise_xor.reduce(features[start:stop,fit,np.arange(6)],axis=0)
                distance=int(np.count_nonzero(actual!=predicted))
                losses[name]+=distance
                exact[name]+=int(distance!=0)
        name=min(METHODS,key=lambda m:(exact[m],losses[m],METHODS.index(m)))
        fit,cut=final[name]
        result[f'roll{width}']=fit,cut,name,int(exact[name])
    return result

def run():
    return [row for seed in SEEDS for row in world(seed,roll_select)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

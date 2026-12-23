"""Paired deadline tightening with unchanged observation windows."""
import json

from delaydrift178 import world

SEEDS=range(17909,17941)

def run():
    return [dict(row,clock_shift=shift) for seed in SEEDS for shift in (0,-1)
            for row in world(seed,shift_clocks=shift,diagnostic=True)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

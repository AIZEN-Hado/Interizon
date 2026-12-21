"""Reject incompatible delay prototypes under independent regime draws."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from delaybank140 import policies,trial

SEEDS=range(14101,14141)
DIRECT=2
REJECT=6

def gate(past,now):
    candidates=dict(policies(past,now))
    cold=candidates['cold']
    prototype=candidates['episode']
    bits=np.arange(now.shape[1])
    gap=int(now[prototype,bits].sum()-now[cold,bits].sum())
    if gap<=DIRECT:
        picked=prototype
    elif gap<=REJECT:
        picked=candidates['episode_edit']
    else:
        picked=cold
    yield 'gated',picked

def run():
    with TemporaryDirectory() as loc:
        return [r for seed in SEEDS for r in trial(seed,Path(loc),gate)]

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

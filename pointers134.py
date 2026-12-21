"""Test a compact as-of index against report bursts under the same output cap."""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
import random
import re

from instruction130 import parse
from long120 import Dense
from pointers133 import evaluate, fixture, outputs, solve

SEEDS = (13409, 13433, 13457)
COPIES = 5
RENAME = dict(zip(
    ('Mira','Dara','Tara','Omar','Iris','Lev','Nira','Mina',
     'Drum','Flute','Gate','Shelf','Dial','Bell','Lamp','Radio'),
    ('Tenzin','Layla','Arjun','Salma','Nolan','Selin','Rowan','Roni',
     'Generator','Monitor','Curtain','Cupboard','Speaker','Latch','Switch','Receiver')
))

@dataclass
class State:
    stamp: str
    source: int
    value: object
    disagrees: bool = False

def latest_states(records, cutoff):
    latest = {}
    for ident, stamp, text in records:
        parsed = parse(text)
        if parsed is None or stamp > cutoff:
            continue
        op, actor, key, value = parsed
        index = (op, actor, key)
        old = latest.get(index)
        if old is None or stamp > old.stamp:
            latest[index] = State(stamp, ident, value)
        elif stamp == old.stamp:
            old.disagrees |= old.value != value
            if ident < old.source:
                old.source, old.value = ident, value
    return latest

def burst(seed):
    rng = random.Random(seed+1)
    for case in fixture(seed):
        op, actor, keys = (case[k] for k in ('operation','actor','keys'))
        gold = set(case['truth_ids'])
        rows = [(stamp,text,ident in gold) for ident,stamp,text in case['records']]
        matching = [(stamp,text) for stamp,text,_ in rows if stamp<=case['asof']
                    and (parsed:=parse(text)) and parsed[:3]==(op,actor,keys[0])]
        if matching:
            stamp, text = max(matching, key=lambda row:(row[0],len(row[1]) if op=='delta' else row[1].endswith('on')))
            rows.extend([(stamp,text,False)] * COPIES)
        rng.shuffle(rows)
        case['truth_ids'] = [i for i,(_,_,gold) in enumerate(rows,1) if gold]
        case['records'] = [(i,t,re.sub(r'\b[A-Za-z]+\b',lambda m:RENAME.get(m[0],m[0]),s))
                           for i,(t,s,_) in enumerate(rows,1)]
        case['actor'] = RENAME[actor]
        case['keys'] = [RENAME[k] for k in keys]
        yield case

def run(model):
    dense = Dense(model)
    result = {}
    for seed in SEEDS:
        for case in burst(seed):
            assert solve(case,[r[0] for r in case['records']]) == case['answer']
            chosen = outputs(case,dense)
            states = latest_states(case['records'],case['asof'])
            operand = [states.get((case['operation'],case['actor'],k)) for k in case['keys']]
            chosen['exact_latest'] = [[s.source] for s in operand if s is not None]
            chosen['indexed_disagreement'] = (chosen['exact_latest']
                if all(s is not None and not s.disagrees for s in operand) else [])
            for name,slots in chosen.items():
                counts = evaluate(case,slots)
                # Copies are interchangeable. Canonical-ID coverage from 133
                # would mark correct copies as misses.
                del counts['top'], counts['available']
                result.setdefault(name,{}).setdefault(case['layout'],Counter()).update(counts)
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('model')
    print(json.dumps(run(parser.parse_args().model),indent=2))

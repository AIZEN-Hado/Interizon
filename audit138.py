"""Prepare and validate a method-blind, case-paired passage sufficiency audit."""
import argparse
import hashlib
import json
from pathlib import Path
import random

from pointers135 import windows

ROOT = Path(__file__).resolve().parent
SEED = 13817
METHODS = ('lexical','anchors_role')

def packets(data,result):
    cases = {case['question_id']:case for case in data}
    rng = random.Random(SEED)
    picked = [r for r in result['rows'] if r['refs'][METHODS[0]]!=r['refs'][METHODS[1]]][:4]
    for serial,row in enumerate(picked,1):
        case = cases[row['id']]
        refmap = {(r.session,r.turn,r.ordinal):r for r in windows(case)}
        titles = list(METHODS)
        rng.shuffle(titles)
        variants = {}
        for label,method in zip('AB',titles,strict=True):
            refs = [refmap[tuple(ref)] for ref in row['refs'][method]]
            variants[label] = [
                dict(date=ref.stamp.isoformat(),text=ref.text) for ref in refs]
        yield dict(serial=serial, question=case['question'],variants=variants),row['id'],titles

def validate(pairs, labels):
    entries = []
    assert len(pairs)==len(labels)
    for (packet,ident,methods),decision in zip(pairs,labels,strict=True):
        assert decision['serial']==packet['serial']
        assert set(decision['variants'])=={'A','B'}
        for letter,method in zip('AB',methods,strict=True):
            variant = decision['variants'][letter]
            spans = []
            for slot,excerpt in variant['quotes']:
                content = packet['variants'][letter][slot-1]['text']
                assert 1<=slot<=len(packet['variants'][letter]) and excerpt.strip()
                start = content.index(excerpt)
                spans.append(dict(slot=slot,start=start,end=start+len(excerpt),
                                  sha256=hashlib.sha256(excerpt.encode()).hexdigest()))
            assert bool(spans)==variant['sufficient']
            entries.append(dict(id=ident,arm=letter,method=method,
                                sufficient=variant['sufficient'],spans=spans))
    return entries

if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('corpus',type=Path)
    p.add_argument('--judgments',type=Path)
    a = p.parse_args()
    data=json.loads(a.corpus.read_text())
    result=json.loads((ROOT/'anchors138.json').read_text())
    pairs=list(packets(data,result))
    if a.judgments is None:
        print(json.dumps([packet for packet,_,_ in pairs],indent=2,ensure_ascii=False))
    else:
        print(json.dumps(validate(pairs,json.loads(a.judgments.read_text())),indent=2))

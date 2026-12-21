"""Out-of-distribution assessment of a previously known target."""
import json
from collections import Counter
from binding58 import Bound
from conflict55 import fields, resolve
from recover64 import recover
from replay63 import models

VALID = [
    'Although I rarely say it, I {verb} {target}',
    'I {verb} {target}, and that is my own view',
    'What I want you to know is that I {verb} {target}',
    'I {verb} {target} after all',
    'My honest answer is that I {verb} {target}',
    'I {verb} {target}, despite what you heard',
]
INVALID = [
    'It is wrong to say that I {verb} {target}',
    'The claim that I {verb} {target} is false',
    'You took my comment to mean I {verb} {target}',
    'I never meant to imply I {verb} {target}',
    'The fictional version of me says I {verb} {target}',
    'I {verb} {target} was what the player read out loud',
]

def run():
    methods = models()
    out = {}
    for mode in ['provisional','bilateral','intersect']:
        db = Bound(':memory:',mode)
        for i, template in enumerate(VALID+INVALID):
            for source, prior, verb, b in [('Ada','like','hate',1),('Ben','hate','like',2)]:
                target = f"topic{i}{source.casefold()}"
                original = db.add(source,1,'prior',f'I {prior} {target}')
                claim = db.add(source,3,'latest',template.format(verb=verb,target=target))
                # The other speaker's update comes after this query's ingestion cutoff.
                other = 'Ada' if source == 'Ben' else 'Ben'
                db.add(other,4,'other',f'I {verb} {target}')
                withdrawal = db.add(source,5,'withdraw','withdraw',claim)
                for stage, t, known in [('live',4,claim),('withdrawn',5,withdrawal)]:
                    change = i < len(VALID) and stage == 'live'
                    target_gold = (claim,3-b) if change else (original,b)
                    answers = {}
                    if mode == 'provisional':
                        e = db.evidence(source,target,t,known)
                        rows = recover(db,source,target,t,known,e)
                        for method, f in methods.items():
                            answers[method] = resolve(rows,lambda e:f(*fields(e)))
                    else:
                        state, sign, ref = db.read(source,target,t,known)
                        answers[mode] = state, sign, (ref,)
                    for method, (state, sign, refs) in answers.items():
                        category = 'new' if change else 'old'
                        label = ('hit' if (refs[0],sign)==target_gold else 'wrong') if state=='D' else state
                        out.setdefault(stage,{}).setdefault(method,Counter())[category+'_'+label]+=1
        db.db.close()
    return out

if __name__=='__main__':print(json.dumps(run(),indent=2))

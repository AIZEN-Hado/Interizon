"""Deterministic WAL interleaving and historical read-watermark ablations."""
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from exceptions164 import project
from proof_memory import ProofMemory

SEEDS=(16809,16829,16861)
MODES=('unanimous','reverse','conflict_repair','redirect')

class NoSnapshot:
    """A test-only connection proxy that drops the read-transaction fence."""
    def __init__(self,db):
        self.db=db
    def execute(self,sql,*args):
        if sql!='BEGIN':
            return self.db.execute(sql,*args)
    def rollback(self):
        self.db.rollback()
    def close(self):
        self.db.close()

class Interleaved(ProofMemory):
    def _read(self,*args):
        atom=super()._read(*args)
        if self.step:
            self.steps+=1
            if self.steps==self.trigger:
                step,self.step=self.step,None
                step()
        return atom

def policies(seed):
    rng=random.Random(seed)
    for index in range(72):
        a,b=rng.sample([1<<j for j in range(8)],2)
        if a<b:
            a,b=b,a
        mode=MODES[index%len(MODES)]
        x=rng.randint(1,30)
        y=x+40
        initial=(x,x) if mode!='conflict_repair' else (x,y)
        changed={'unanimous':(y,y),'reverse':(y,y),'conflict_repair':(y,y),
                 'redirect':(None,y)}[mode]
        if mode=='reverse':
            initial,changed=changed,initial
        yield mode,a,b,initial,changed

def grade(path,mode,a,b,begin,end,variant):
    writer=ProofMemory(path)
    writer.db.execute('PRAGMA journal_mode=WAL')
    f=lambda t,values:[('operator',str(k),'cap',t,v) for k,v in zip((a,b),values)]
    writer.append(f(1,begin))
    key=('operator','cap',a|b)
    prior=project(writer,*key,None,None,'partial')
    watermark=writer.db.execute('SELECT max(id) FROM event').fetchone()[0]
    reader=Interleaved(path)
    if variant!='fenced':
        reader.db=NoSnapshot(reader.db)
    reader.step=lambda:writer.append(f(2,end))
    reader.steps=0
    reader.trigger=2
    observed=project(reader,*key,None,watermark if variant=='watermarked' else None,'partial')
    assert reader.steps==2 and reader.step is None
    reader.close()
    latest=project(writer,*key,None,None,'partial')
    writer.close()
    if variant!='unfenced':
        assert observed==prior
    return Counter(n=1,consistent=observed in (prior,latest),
                   prior=observed==prior,latest=observed==latest,
                   artificial_conflict=observed.state=='conflict' and
                     prior.state!='conflict' and latest.state!='conflict')

def run():
    result={}
    with TemporaryDirectory() as folder:
        for seed in SEEDS:
            for i,(mode,a,b,begin,end) in enumerate(policies(seed)):
                for arm in ('fenced','watermarked','unfenced'):
                    path=Path(folder)/f'{seed}-{i}-{arm}'
                    result.setdefault(arm,{}).setdefault(mode,Counter()).update(
                        grade(path,mode,a,b,begin,end,arm))
    return result

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

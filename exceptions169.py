"""Emit and replay two-source conflict witnesses at a fixed snapshot."""
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from exceptions164 import project
from proof_memory import ProofMemory

SEEDS=(16913,16939,16971)

def witnesses(db,role,topic,context,tick,known):
    """Read every maximal active rule, with same-tick contrary evidence."""
    visible=db.execute("""
        SELECT id,CAST(scope AS INT),tick,payload FROM event
        WHERE actor=? AND item=? AND tick<=? AND id<=?
          AND (CAST(scope AS INT)&?)=CAST(scope AS INT)
        ORDER BY tick DESC,id
    """,(role,topic,tick,known,context))
    groups={}
    for ident,mask,effective,payload in visible:
        if mask not in groups:
            groups[mask]=(effective,{payload:ident})
        elif groups[mask][0]==effective:
            groups[mask][1].setdefault(payload,ident)
    active=[m for m,(_,payloads) in groups.items() if set(payloads)!={'null'}]
    maximal=[m for m in active if not any(m!=n and m&n==m for n in active)]
    return [(ident,mask,payload) for mask in maximal
            for payload,ident in groups[mask][1].items()]

def conflict_receipt(db,role,topic,ctx,tick,known=None):
    db.execute('BEGIN')
    try:
        if known is None:
            known=db.execute('SELECT coalesce(max(id),0) FROM event').fetchone()[0]
        entries=sorted(witnesses(db,role,topic,ctx,tick,known))
        if entries:
            first=entries[0]
            for other in entries[1:]:
                if first[2]!=other[2]:
                    return (role,topic,ctx,tick,known,(first[0],other[0])),len(entries)
        return None,len(entries)
    finally:
        db.rollback()

def check(receipt,events):
    role,topic,ctx,tick,known,refs=receipt
    allowed=[]
    for i,(who,scope,field,t,val) in enumerate(events,1):
        if i<=known and who==role and field==topic and t<=tick and scope&ctx==scope:
            allowed.append((i,scope,t,val))
    retained=[r for r in allowed if not any(
        new[1]==r[1] and new[2]>r[2] for new in allowed)]
    active={s for _,s,_,v in retained if v is not None}
    # A scope with a same-timestamp tombstone/value pair is active by
    # definition. Then only maximal active scopes may supply witnesses.
    retained=[r for r in retained if r[1] in active and
              not any(r[1]!=s and r[1]&s==r[1] for s in active)]
    actual={i:v for i,_,_,v in retained if i in refs}
    return len(actual)==2 and len(set(actual.values()))==2

def batch(seed,path):
    rng=random.Random(seed)
    db=ProofMemory(path)
    events=[]
    saved=[]
    counters=Counter()
    try:
        for i in range(100):
            scenario=('conflict','scope_tie','agreement','shadowed','withdraw_then_conflict')[i%5]
            tag=f'scope-{i}'
            terms=rng.sample([1<<j for j in range(12)],6)
            context=sum(terms)
            arms=[('owner',mask,tag,2,8 if scenario=='agreement' else rng.randint(1,17))
                  for mask in terms]
            if scenario=='scope_tie':
                arms += [('owner',context,tag,3,None),('owner',context,tag,3,11)]
            elif scenario in ('shadowed','withdraw_then_conflict'):
                arms.append(('owner',context,tag,3,21))
            if scenario=='withdraw_then_conflict':
                arms.append(('owner',context,tag,4,None))
            rng.shuffle(arms)
            events.extend(arms)
            db.append((a,str(m),r,t,v) for a,m,r,t,v in arms)
            for tick in (2,3,4):
                known=len(events)
                receipt,full=conflict_receipt(db.db,'owner',tag,context,tick,known)
                decision=project(db,'owner',tag,context,tick,known,'partial')
                assert bool(receipt)==(decision.state=='conflict')
                if receipt:
                    assert check(receipt,events)
                    saved.append(receipt)
                    counters.update(conflicts=1,full_refs=full,minimal_refs=2)
                counters.update(n=1)
            later=('owner',context,tag,5,42)
            events.append(later)
            db.append([('owner',str(context),tag,5,42)])
            assert project(db,'owner',tag,context,5,len(events),'partial').value==42
            assert conflict_receipt(db.db,'owner',tag,context,5)[0] is None
            counters.update(resolved_after=1)
    finally:
        db.close()
    db=ProofMemory(path)
    try:
        for prior in saved:
            again,_=conflict_receipt(db.db,*prior[:5])
            assert again==prior and check(again,events)
            counters.update(reopened=1)
    finally:
        db.close()
    return counters

def run():
    with TemporaryDirectory() as root:
        return {seed:batch(seed,Path(root)/str(seed)) for seed in SEEDS}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))

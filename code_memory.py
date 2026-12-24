"""Multi-tier memory for facts about code that keeps changing.

episodic    every observation ever made, append only: what was asked, the answer, the release, the lines it ran
semantic    the current answer for each question, the release that last confirmed it, and how doubtful it is now
working     one session: the few memories a task needs, and which of them to recheck before use
procedural  the rule that turns code edits into doubt; its name is stored with the doubt it produced

No language model is used. Nothing is deleted: a changed answer supersedes the old one.
"""
import json
import sqlite3

SCHEMA='''
CREATE TABLE IF NOT EXISTS episode(id INTEGER PRIMARY KEY, key TEXT NOT NULL, answer TEXT NOT NULL,
    release INTEGER NOT NULL, trace TEXT NOT NULL, kind TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS episode_key ON episode(key,id);
CREATE TABLE IF NOT EXISTS belief(key TEXT PRIMARY KEY, episode INTEGER NOT NULL REFERENCES episode(id),
    confirmed INTEGER NOT NULL, doubt REAL NOT NULL, rule TEXT NOT NULL, live INTEGER NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS entry(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, source TEXT NOT NULL, key TEXT NOT NULL,
    state TEXT NOT NULL, tier TEXT NOT NULL, trust TEXT NOT NULL, text TEXT NOT NULL, reasons TEXT NOT NULL);
'''

def rare_edits(ties,members,total,release=None):
    """Doubt = sum over edits a memory ran of 1 / (memories that ran the same edit).

    An edit in code that everything passes through seldom breaks anyone; one that
    only this memory ran is telling. Memories confirmed in the same release are
    compared with each other, so counts are scaled to the size of the whole store.
    Editing another part of a function it ran counts a thousandth as much.
    """
    ran={}
    for k in members:
        for h,kind in ties[k]:
            if kind<2: ran[h,kind]=ran.get((h,kind),0)+1
    scale=total/len(members)
    return {k:sum((1. if kind==0 else 1e-3)/max(1.,scale*ran[h,kind]) for h,kind in ties[k] if kind<2) for k in members}

class CodeMemory:
    def __init__(self,path=':memory:',rule=rare_edits):
        self.db=sqlite3.connect(path);self.db.executescript(SCHEMA);self.rule=rule

    def close(self):
        self.db.close()

    def observe(self,key,answer,release,trace):
        """Record what the code did. Returns new, confirmed or changed."""
        text=json.dumps(answer)
        with self.db:
            old=self.db.execute('SELECT e.answer,b.confirmed FROM belief b JOIN episode e ON e.id=b.episode WHERE b.key=?',(key,)).fetchone()
            if old and release<old[1]:
                raise ValueError('an older release cannot replace a newer observation')
            kind='new' if old is None else 'confirmed' if old[0]==text else 'changed'
            ref=self.db.execute('INSERT INTO episode(key,answer,release,trace,kind) VALUES(?,?,?,?,?)',
                                (key,text,release,json.dumps(trace,sort_keys=True),kind)).lastrowid
            self.db.execute('INSERT OR REPLACE INTO belief VALUES(?,?,?,0,?,1)',(key,ref,release,self.rule.__name__))
        return kind

    def admit(self,gate,event):
        """The only way in for text: decisions, notes, builds, pages. Quarantined text is kept apart, never recalled."""
        v=gate.check(event)
        with self.db:
            if v.action!='drop':
                self.db.execute('INSERT INTO entry(kind,source,key,state,tier,trust,text,reasons) VALUES(?,?,?,?,?,?,?,?)',
                                (event.kind,event.source,event.key,v.action,v.tier,v.trust,v.text,json.dumps(v.reasons)))
            for package in v.recheck if v.action=='store' else []: self.suspect(package)
        return v

    def suspect(self,package):
        """A dependency changed: every memory that ran its code is in doubt until rechecked."""
        part='/'+package.lower().replace('-','_')+'/';hit=[]
        for key,trace in self.db.execute('SELECT b.key,e.trace FROM belief b JOIN episode e ON e.id=b.episode WHERE b.live=1').fetchall():
            if any(part in '/'+f.lower() for f in json.loads(trace)): hit.append(key)
        self.db.executemany('UPDATE belief SET doubt=doubt+1 WHERE key=?',[(k,) for k in hit])
        return hit

    def entries(self,trust=('proven','stated')):
        """What was admitted, at the trust levels asked for."""
        marks=','.join('?'*len(trust))
        return [dict(kind=k,source=s,key=x,tier=t,trust=r,text=y) for k,s,x,t,r,y in self.db.execute(
            f"SELECT kind,source,key,tier,trust,text FROM entry WHERE state='store' AND trust IN ({marks}) ORDER BY id",list(trust))]

    def retire(self,keys):
        """The subject no longer exists. The history stays."""
        with self.db:
            self.db.executemany('UPDATE belief SET live=0 WHERE key=?',[(k,) for k in keys])

    def upgrade(self,link):
        """The code moved on. link(release, {key: trace}) gives each memory's edits since that release."""
        rows=self.db.execute('SELECT b.key,b.confirmed,e.trace FROM belief b JOIN episode e ON e.id=b.episode WHERE b.live=1 ORDER BY b.key').fetchall()
        groups={}
        for key,release,trace in rows: groups.setdefault(release,{})[key]=trace
        with self.db:
            for release,members in groups.items():
                ties=link(release,members)
                doubt=self.rule(ties,sorted(members),len(rows),release)
                self.db.executemany('UPDATE belief SET doubt=?,rule=? WHERE key=?',[(d,self.rule.__name__,k) for k,d in doubt.items()])

    def session(self,keys,checks):
        """Working memory for one task: the beliefs it needs, and which to recheck first."""
        marks=','.join('?'*len(keys))
        rows=self.db.execute(f'SELECT b.key,e.answer,b.confirmed,b.doubt FROM belief b JOIN episode e ON e.id=b.episode WHERE b.live=1 AND b.key IN ({marks})',list(keys)).fetchall()
        found={k:dict(answer=json.loads(a),confirmed=c,doubt=d) for k,a,c,d in rows}
        order=sorted((k for k in keys if k in found),key=lambda k:-found[k]['doubt'])
        return found,order[:checks]

    def history(self,key):
        return [dict(answer=json.loads(a),release=r,kind=k) for a,r,k in
                self.db.execute('SELECT answer,release,kind FROM episode WHERE key=? ORDER BY id',(key,))]

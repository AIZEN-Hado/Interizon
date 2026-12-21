"""A replayable research sidecar. No write path into the fact ledger."""
import sqlite3
import numpy as np
from active import M,MEANINGS,COST,information,update

class Session:
    def __init__(self,path,key,budget=10,reference=True):
        self.db=sqlite3.connect(path)
        self.key=key
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,budget INTEGER,ref INTEGER);
        CREATE TABLE IF NOT EXISTS probes(id TEXT,step INTEGER,action INTEGER,result INTEGER,
            PRIMARY KEY(id,step));
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO sessions VALUES(?,?,?)",(key,budget,int(reference)))
        self.remaining,self.reference=self.db.execute("SELECT budget,ref FROM sessions WHERE id=?",(key,)).fetchone()
        self.belief=np.full((1,M,2),1/(2*M))
        self.step=0
        for action,result in self.db.execute("SELECT action,result FROM probes WHERE id=? ORDER BY step",(key,)):
            self.apply(action,result)

    def apply(self,a,y):
        self.belief=update(self.belief,np.array([a]),np.array([y]))
        self.remaining-=int(COST[a])
        self.step+=1

    def propose(self):
        if self.remaining<=0: return None
        values=information(self.belief)[0]/COST
        valid=(COST<=self.remaining)&(np.arange(8)<(8 if self.reference else 4))
        return int(np.argmax(np.where(valid,values,-np.inf)))

    def record(self,a,y):
        if type(a)!=int or type(y)!=int or a!=self.propose() or not 0<=y<=6:
            raise ValueError("unexpected action or outcome")
        with self.db:
            self.db.execute("INSERT INTO probes VALUES(?,?,?,?)",(self.key,self.step,a,y))
        self.apply(a,y)

    def suggestion(self,shared_risk):
        """Sensitivity analysis under a stipulated probability of a global sign flip."""
        if not 0<=shared_risk<=1: raise ValueError("invalid probability")
        p=self.belief.sum(axis=2)[0]
        reverse=[MEANINGS.index((u,f,-s,r)) for u,f,s,r in MEANINGS]
        q=(1-shared_risk)*p+shared_risk*p[reverse]
        return MEANINGS[q.argmax()] if q.max()>=.99 else None

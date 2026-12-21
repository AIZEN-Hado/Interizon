"""Opt-in evidence store. One sentence per event. IDs order ingestion."""
import sqlite3,re
from bilateral import bilateral
from preference import preference
from spans import spans

def extract(mode,text,actor,t):
    if mode=="intersect":
        from admission import admit
        x,tier=admit(text,actor,t)
        if x and x!=bilateral(text,actor,t):tier="P"
        return x,tier
    if mode=="admit":
        from admission import admit
        return admit(text,actor,t)
    if mode=='immediate':x=preference(text,actor,t)
    else:x=bilateral(text,actor,t)
    state='D'
    if mode=='provisional':
        if not x:
            candidates,_=spans(text,actor)
            x=candidates[0] if candidates else None
            state='P'
        if x and (re.search(r'[,;:—–]| - ',text) or len(x[0][2].split())>7):state='P'
    return (x,state) if x else (None,'U')

class Store:
    def occurrence(self,m,text):return m[-1]
    def __init__(self,path,mode):
        self.mode=mode
        self.db=sqlite3.connect(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS journal(id INTEGER PRIMARY KEY, actor TEXT, t INTEGER, src TEXT,
        raw TEXT, target TEXT, sign INTEGER, tier TEXT, lo INTEGER, hi INTEGER, retract INTEGER);
        CREATE INDEX IF NOT EXISTS lookup ON journal(actor,target,t,id);
        CREATE INDEX IF NOT EXISTS revoke ON journal(retract,id);
        CREATE TABLE IF NOT EXISTS settings(mode TEXT PRIMARY KEY);
        """)
        with self.db:
            if not self.db.execute('select 1 from settings').fetchone():
                self.db.execute('insert into settings values (?)',(mode,))
            if self.db.execute('select mode from settings').fetchone()!=(mode,):raise ValueError('mode mismatch')

    def add(self,a,t,src,text,retract=None):
        x,state=extract(self.mode,text,a,t) if retract is None else (None,'U')
        target=sign=lo=hi=None
        if retract is not None and not self.db.execute(
            'select 1 from journal where id=? and actor=? and retract is null',(retract,a)).fetchone():
            raise ValueError('invalid retraction')
        if x:
            target,sign=x[0][2],x[1]
            m=list(re.finditer(re.escape(target).replace(r'\ ',r'\s+'),text.replace('’',"'"),re.I))
            if m:lo,hi=self.occurrence(m,text).span()
            else:state='U'
        with self.db:
            return self.db.execute('insert into journal values(NULL,?,?,?,?,?,?,?,?,?,?)',
                (a,t,src,text,target,sign,state,lo,hi,retract)).lastrowid

    def read(self,a,target,t,known):
        rows=self.db.execute("""select id,sign,tier,src,raw,lo,hi,t from journal j
          where actor=? and target=? and t<=? and id<=? and tier!='U'
          and not exists(select 1 from journal r where r.retract=j.id and r.id<=? and r.t<=?)
          order by t desc,id desc""",(a,target,t,known,known,t)).fetchall()
        if self.mode=="intersect":rows=[r for r in rows if r[2]=="D"]
        if not rows or self.mode=='closed':return 'U',0,None
        r=rows[0]
        if self.mode=='diverse':
            if not any(x[1]==r[1] and x[3]!=r[3] and x[4].casefold()!=r[4].casefold() for x in rows[1:]):
                return 'U',0,None
        return r[2],r[1],r[0]

    def evidence(self,actor,target,t,known):
        """Audit view includes pending rows and the exact raw target slice."""
        rows=self.db.execute("""select id,t,src,raw,lo,hi,sign,tier from journal j
          where actor=? and target=? and t<=? and id<=? and tier!='U'
          and not exists(select 1 from journal r where r.retract=j.id and r.id<=? and r.t<=?)
          order by t desc,id desc""",(actor,target,t,known,known,t))
        return [dict(actor=actor,ingestion=i,time=u,source=s,text=r,span=(l,h),
                     surface=r[l:h],sign=b,tier=v) for i,u,s,r,l,h,b,v in rows]

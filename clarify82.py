"""Structured clarification of an exact pending mention."""
from mentions78 import Journal
from pending81 import cautious

class Clarified(Journal):
    def __init__(self,path):
        super().__init__(path,cautious)
        self.db.execute("""CREATE TABLE IF NOT EXISTS clarification(
          event INTEGER PRIMARY KEY, ref INTEGER NOT NULL, lo INTEGER NOT NULL,
          decision TEXT NOT NULL CHECK(decision IN ('confirm','reject','pending')))""")
        self.db.execute('CREATE INDEX IF NOT EXISTS clarification_ref ON clarification(ref,lo,event)')

    def clarify(self, actor, time, ref, offset, target, sign, decision, *, raw=None, source="clarification"):
        if decision not in ('confirm','reject','pending'):
            raise ValueError('Unknown decision')
        with self.db:
            row=self.db.execute("""SELECT j.actor,j.t,m.target,m.sign,m.kind
                FROM mention m JOIN journal j ON j.id=m.event WHERE m.event=? AND m.lo=?""",
                (ref,offset)).fetchone()
            if not row or row != (actor,row[1],target,sign,'pending') or time<row[1]:
                raise ValueError('Clarification must match a visible-origin pending mention')
            event=self.db.execute("""INSERT INTO journal(actor,t,raw,src)
                VALUES(?,?,?,?)""",(actor,time,raw if raw is not None else "structured clarification",source)).lastrowid
            self.db.execute('INSERT INTO clarification VALUES(?,?,?,?)',(event,ref,offset,decision))
        return event

    def _evidence_rows(self,actor,target,time,known):
        return self.db.execute("""WITH active AS (
            SELECT id,t FROM journal j WHERE j.actor=:actor AND j.t<=:time AND j.id<=:known
            AND NOT EXISTS (SELECT 1 FROM journal w WHERE w.retract=j.id AND w.t<=:time AND w.id<=:known)
            )
            SELECT m.event,m.lo,m.sign,m.kind,c.event,c.decision
            FROM mention m JOIN active a ON a.id=m.event
            LEFT JOIN clarification c ON c.event=(
              SELECT r.event FROM clarification r JOIN active ra ON ra.id=r.event
              WHERE r.ref=m.event AND r.lo=m.lo ORDER BY ra.t DESC,ra.id DESC LIMIT 1
            )
            WHERE m.target=:target ORDER BY a.t DESC,a.id DESC,m.lo DESC""",
            dict(actor=actor,target=target,time=time,known=known))

    def view(self,actor,target,time,known,policy='linked'):
        if policy not in ('linked','immediate','prior','original'):
            raise ValueError('Unknown policy')
        rows=self._evidence_rows(actor,target,time,known)
        pending=[]
        for event,offset,sign,kind,correction,decision in rows:
            if kind in ('quote','cancel'):
                continue
            ref=(event,offset)
            if kind=='pending':
                if policy=='prior' or (policy=='linked' and decision=='reject'):
                    continue
                if policy=='original' or (policy=='linked' and decision!='confirm'):
                    pending.append((ref,sign,correction if policy=='linked' else None))
                    continue
            for other,b,last in pending:
                if b!=sign:
                    return 'C',0,(other,ref),tuple(x for x in (last,correction) if x is not None and policy=='linked')
            return 'D',sign,(ref,), (correction,) if correction is not None and policy=='linked' else ()
        if pending:
            first,sign,last=pending[0]
            for other,b,other_last in pending[1:]:
                if b!=sign:
                    return 'C',0,(first,other),tuple(x for x in (last,other_last) if x is not None)
            return 'P',sign,(first,), (last,) if last is not None else ()
        return 'U',0,(),()

    def clarification_history(self,actor,ref,offset,time,known):
        """Audit visible decisions, including rejects that suppressed the mention."""
        return self.db.execute("""SELECT c.event,c.decision FROM clarification c
            JOIN journal j ON j.id=c.event WHERE j.actor=? AND c.ref=? AND c.lo=? AND j.t<=? AND j.id<=?
            AND NOT EXISTS(SELECT 1 FROM journal w WHERE w.retract=j.id AND w.t<=? AND w.id<=?)
            ORDER BY j.t,j.id""",(actor,ref,offset,time,known,time,known)).fetchall()

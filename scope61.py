from ceiling60 import *
YES=['',', and always have',' — every evening',', particularly at brunch',' - on Sundays',', in moderation']
NO=[' — cancel that',', she recited',' — rehearsing my part',', he speculates',' - in my screenplay',', my roommate alleges']
def test():
    db=Bound(':memory:','provisional')
    out={}
    for j,end in enumerate(YES+NO):
        for verb,b in [('like',1),('dislike',2)]:
            a,k='Sam','tea'
            s=f'I {verb} {k}'+end
            idx=db.add(a,j,'source',s)
            row=db.db.execute('select target from journal where id=?',(idx,)).fetchone()[0]
            es=[e for e in db.evidence(a,row,j,idx) if e['ingestion']==idx]
            state,sign,_=resolve(es,dedup)
            for name,x in [('literal',literal(s,a,j)),('bilateral',bilateral(s,a,j)),
                           ('factor',(('pref',a,row),sign) if state=='D' else None)]:
                d=out.setdefault(name,Counter())
                if j<len(YES):d['hit' if x==(('pref',a,k),b) else 'miss']+=1
                else:d['false' if x else 'withheld']+=1
    db.db.close()
    return out
if __name__=='__main__':print(json.dumps(test()))

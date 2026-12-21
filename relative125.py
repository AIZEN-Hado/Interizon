"""Represent a narrow set of relative expressions as bounded intervals."""
import calendar,json,re,sys
from pathlib import Path
from long120 import Dense
from dates124 import dated,day,run

NUMBER={w:i for i,w in enumerate('zero one two three four five six seven eight nine ten eleven twelve'.split())}
NUM=r'\d{1,2}|'+ '|'.join(NUMBER)
REL=re.compile(rf'\b(?:(about|around|roughly|approximately)\s+)?(?:a|an|({NUM}))\s+(day|week|month|year)s?\s+ago\b',re.I)
POINT={'today':0,'yesterday':1,'the day before yesterday':2}

def previous_month(anchor,n):
    months=anchor.year*12+anchor.month-1-n
    year,offset=divmod(months,12)
    month=offset+1
    return day(year,month,min(anchor.day,calendar.monthrange(year,month)[1])).toordinal()

def relative(s,anchor):
    result=dated(s,anchor)
    now=anchor.toordinal()
    selected=s.casefold()
    for m in re.finditer(r'\b(?:the day before yesterday|yesterday|today)\b',selected):
        t=now-POINT[m[0]]
        result.add((t,t))
    for m in REL.finditer(selected):
        n=(int(m[2]) if m[2].isdigit() else NUMBER[m[2]]) if m[2] else 1
        unit=m[3]
        t=now-n*(1 if unit=='day' else 7) if unit in ('day','week') else previous_month(anchor,n*(12 if unit=='year' else 1))
        approx={'day':1,'week':3,'month':7,'year':30}[unit] if m[1] else 0
        result.add((t-approx,min(now,t+approx)))
    for m in re.finditer(r'\blast (week|month|summer)\b',selected):
        if m[1]=='week':
            end=now-anchor.weekday()-1
            result.add((end-6,end))
        elif m[1]=='month':
            last=anchor.replace(day=1).toordinal()-1
            result.add((day.fromordinal(last).replace(day=1).toordinal(),last))
        else:
            year=anchor.year-int(anchor.month<9)
            result.add((day(year,6,1).toordinal(),day(year,8,31).toordinal()))
    return result

if __name__=='__main__':
    corpus=json.loads(Path(sys.argv[1]).read_text())
    dense=Dense(sys.argv[2])
    print(json.dumps(dict(adaptation=run(corpus,dense,start=184,stop=344,extract=relative),
                     fresh=run(corpus,dense,start=344,stop=500,extract=relative),
                     fresh_control=run(corpus,dense,start=344,stop=500)),indent=2))

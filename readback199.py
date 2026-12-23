"""How reliable is a human "yes"? Natural read-backs in spoken Taskmaster-1 calls.

audit   list read-backs whose time or count differs from the user's last value,
        with the user's reply withheld, for blind judging
reveal  replies for the cases judged to be slips
score   rates with Wilson intervals
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import re
import sys

UNITS=dict(zip('one two three four five six seven eight nine ten eleven twelve'.split(),range(1,13)))
ASK={'num.tickets':r'how many (tickets|people)|number of tickets','num.guests':r'how many|party size|number of (people|guests)',
     'num.people':r'how many|number of (people|riders)','time.start':r'(what|which) (show ?)?times?\b|what showtime|when (did|do|would)',
     'time.reservation':r'what time|when (did|do|would)','time.pickup':r'what time|when (did|do|would)',
     'time.appt':r'what time|when (did|do|would)','num.drink':r'how many'}

def split(ident):
    n=int(sha256(('199:'+ident).encode()).hexdigest(),16)%10
    return 'design' if n<6 else 'test'

def clock(text):
    """Times on a 12-hour clock, since callers often omit am and pm."""
    text=text.lower().replace('.','').replace('noon','12:00').replace("o'clock",'').replace('o clock','')
    out={(int(h)%12)*60+int(m or 0)
         for h,m in re.findall(r'(?<![\d$/])(\d{1,2})(?::| )?([0-5]\d)?(?=\s*(?:[ap]m?\b|$|[^\d/:%]))',text)
         if 1<=int(h)<=12 and not re.search(h+r'(st|nd|rd|th)\b',text)}
    return out or {(n%12)*60+(30 if 'thirty' in text else 0) for w,n in UNITS.items() if re.search(rf'\b{w}\b',text)}

def parse(slot,text):
    if slot.startswith('time.'):
        found=clock(text)
    elif slot.startswith('num.'):
        found={int(x) for x in re.findall(r'\b\d{1,2}\b',text)}|{n for w,n in UNITS.items() if re.search(rf'\b{w}\b',text.lower())}
    else:
        return None
    return next(iter(found)) if len(found)==1 else None

def turns(d):
    out=[]
    for u in d['utterances']:
        marks=[]
        for s in u.get('segments',[]):
            for a in s['annotations']:
                parts=a['name'].split('.')[1:]
                if parts and parts[-1] in ('accept','reject'):
                    parts=parts[:-1]
                if parts:
                    marks.append(('.'.join(parts),s['text'],parse('.'.join(parts),s['text'])))
        if out and out[-1]['who']==u['speaker']:
            out[-1]['text']+=' // '+u['text']
            out[-1]['marks']+=marks
        else:
            out.append(dict(who=u['speaker'],text=u['text'],marks=marks))
    return out

def load(path,part):
    return [(d['conversation_id'],turns(d)) for d in json.loads(Path(path).read_text()) if split(d['conversation_id'])==part]

def readbacks(T):
    """Agent turns voicing 3+ slots, at least two already discussed."""
    seen=defaultdict(list)
    for i,t in enumerate(T):
        if t['who']=='ASSISTANT':
            now=defaultdict(set)
            for k,_,v in t['marks']:
                now[k].add(v)
            if len(now)>=3 and sum(k in seen for k in now)>=2:
                for k,vs in now.items():
                    said=[(j,v) for j,who,v in seen[k] if who=='USER' and v is not None]
                    if len(vs)==1 and None not in vs and said:
                        v=next(iter(vs))
                        j,u=said[-1]
                        offered=any(who=='ASSISTANT' and jj>=j and x==v for jj,who,x in seen[k])
                        yield dict(turn=i,said=j,slot=k,user=u,agent=v,offered=offered)
        for k,_,v in t['marks']:
            seen[k].append((i,t['who'],v))

def disputes(T,r):
    """The next user turn voices a different value for the same slot."""
    if r['turn']+1>=len(T):
        return False
    new={v for k,_,v in T[r['turn']+1]['marks'] if k==r['slot']}-{None}
    return bool(new) and new!={r['agent']}

def reasked(T):
    """The agent asks for a slot the user already gave, voicing no value."""
    last={}
    for i,t in enumerate(T):
        if t['who']=='ASSISTANT' and i+1<len(T):
            for k,pattern in ASK.items():
                if k in last and last[k][1]<i and re.search(pattern,t['text'].lower()) and not any(x[0]==k for x in t['marks']):
                    new={v for kk,_,v in T[i+1]['marks'] if kk==k}
                    if len(new)==1 and None not in new:
                        yield k,last[k][0],new.pop(),i,last[k][1]
        for k,_,v in t['marks']:
            if v is not None:
                if t['who']=='USER':
                    last[k]=(v,i)
                elif k in last and last[k][0]!=v:
                    del last[k]

def wilson(k,n,z=1.96):
    if not n:
        return None
    p=k/n
    mid=(p+z*z/2/n)/(1+z*z/n)
    half=z*sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n)
    return [round(p,4),round(mid-half,4),round(mid+half,4)]

def cases(data):
    out=[]
    for ident,T in data:
        for r in readbacks(T):
            if r['user']!=r['agent'] and not r['offered']:
                out.append((f"{ident}:{r['turn']}:{r['slot']}",T,r))
    return out

def score(data,judged):
    c=Counter()
    for _,T in data:
        for r in readbacks(T):
            if r['user']==r['agent']:
                c.update(correct=1,false_dispute=disputes(T,r))
        for _,a,b,_,_ in reasked(T):
            c.update(reasked=1,repeated=a==b)
    slips={k:v for k,v in judged.items() if v['slip']}
    c['slips']=len(slips)
    c['caught_next']=sum(v['caught']=='next' for v in slips.values())
    c['caught_ever']=sum(v['caught'] in ('next','later') for v in slips.values())
    return dict(counts=dict(c),false_dispute=wilson(c['false_dispute'],c['correct']),repeated=wilson(c['repeated'],c['reasked']),
                caught_next=wilson(c['caught_next'],c['slips']),caught_ever=wilson(c['caught_ever'],c['slips']),
                by_kind={kind:wilson(sum(v['caught']=='next' for k,v in slips.items() if f':{kind}.' in k),
                                     sum(f':{kind}.' in k for k in slips)) for kind in ('time','num')})

if __name__=='__main__':
    mode,path,part=sys.argv[1:4]
    data=load(path,part)
    if mode=='audit':
        for n,(key,T,r) in enumerate(cases(data)):
            print(f"\n#{n} {key} user={r['user']} agent={r['agent']}")
            for t in T[max(0,r['said']-1):r['turn']+1]:
                print('  ',t['who'][0],t['text'].replace('\n',' ')[-420:])
    elif mode=='reveal':
        judged=json.loads(Path(sys.argv[4]).read_text())
        for n,(key,T,r) in enumerate(cases(data)):
            if judged[key]['slip']:
                print(f"\n#{n} {key} user={r['user']} agent={r['agent']}")
                for t in T[r['turn']+1:r['turn']+5]:
                    print('  ',t['who'][0],t['text'].replace('\n',' ')[:260])
    else:
        print(json.dumps(dict(split=part,data=sha256(Path(path).read_bytes()).hexdigest(),calls=len(data))|
                         score(data,json.loads(Path(sys.argv[4]).read_text())),indent=1))

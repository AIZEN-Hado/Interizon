"""Writes session.log: the raw log of the whole project, from items.py and real output of the project. build.py [--check]"""
import random,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from items import ITEMS
from items2 import AREAS2,ITEMS2
RULE=("{t}","Before I forget: {t}","One more thing, for whenever you get to it. {t}","I talked to the office today. {t}","{t} Just so you know.","Something else. {t}")
FOUND=("While looking around I found something out. {t}","Good to know for later: {t}","I checked that with them. {t}")
FAILED=("That didn't work. {t}","A dead end: {t}")
CHAT=(("Can you have a look at {a} today? Nothing big, just make sure it is tidy.","Sure. I'll read it first and run the tests."),("Good morning. Let's go on with {a}.","Good morning. Let me see where {a} stands."),
      ("The office asked about {a} again. Is it all right?","I'll check it now."),("Could you go through {a} once more?","Yes, reading it now."))
NAMES="Berg Dahl Moen Lunde Vik Haugen Strand Nes Lie Bakken Solberg Eide".split()
def table(rng,area):
    head=dict(fuel="day        vessel  hours  crew",board="day        route   boats  delay").get(area,"day        number  who       state")
    return '\n'.join([head]+[f"2025-{rng.randint(1,12):02}-{rng.randint(1,28):02}  {rng.randint(1000,9999)}    {rng.choice(NAMES):<9} {rng.choice(('open','closed','waiting','checked'))}" for _ in range(rng.randint(14,30))])
def tests(rng,area):
    n=rng.randint(9,20);t=[f"test_{rng.choice(('open','find','day','order','empty','sum','list','name'))}_{rng.randint(1,40)} (tests.test_{area}.{area.title()}) ... ok" for _ in range(n)]
    return '\n'.join(t+['','-'*70,f"Ran {n} tests in 0.{rng.randint(10,99):03}s",'','OK'])
def build(seed=21201,ITEMS=ITEMS,first=1,per=2,fills=9):
    rng=random.Random(seed);sessions=[]
    for area in dict.fromkeys(i[0] for i in ITEMS):
        mine=[i for i in ITEMS if i[0]==area]
        while True:
            rng.shuffle(mine);pairs=[mine[k:k+per] for k in range(0,len(mine),per)]
            if not any({'old','new'}<={i[3] for i in p if len(i)>3} for p in pairs): break
        sessions+=[(area,p) for p in pairs]
    rng.shuffle(sessions);where={}
    for n,(a,p) in enumerate(sessions):
        for i in p:
            if len(i)>3: where[a,i[3]]=n
    for a in {a for a,_ in where}:                       # the change comes after what it changes
        o,n=where[a,'old'],where[a,'new']
        if o>n: sessions[o],sessions[n]=sessions[n],sessions[o]
    out=[]
    for n,(area,pair) in enumerate(sessions,first):
        a=area if area!='*' else rng.choice(('crew','cargo','reports'));ask,answer=rng.choice(CHAT)
        code=(HERE/'project'/'kestrel'/f'{a}.py').read_text().rstrip();part=[f"===== session {n}, {a} =====",f"USER: {ask.format(a=a)}",f"ASSISTANT: {answer}",f"$ cat kestrel/{a}.py",code]
        fill=[f"$ python3 bin/show.py {a}\n{table(rng,a)}",f"$ python3 -m unittest -v tests.test_{a}\n{tests(rng,a)}",f"$ git log --oneline -6\n"+'\n'.join(f"{rng.randrange(16**7):07x} {rng.choice(('Tidy','Rename parts of','Add a test for','Simplify','Move helpers in'))} {rng.choice((a,a,'reports','booking'))}" for _ in range(6)),f"$ python3 bin/show.py {a} --old\n{table(rng,a)}"]
        rng.shuffle(fill);fill=fill[:fills];spoken=[]
        for i in pair:
            t=i[2]
            spoken.append(f"USER: {rng.choice(RULE).format(t=t)}\nASSISTANT: {rng.choice(('Noted.','Understood.','All right, I will keep to that.'))}" if i[1]=='rule' else
                f"ASSISTANT: {rng.choice(FOUND).format(t=t)}" if i[1]=='fact' else f"ASSISTANT: {rng.choice(FAILED).format(t=t)}\nUSER: Pity. Leave it then." if i[1]=='failed' else
                f"ASSISTANT: I would like to settle one thing. {t}\nUSER: Yes, do it like that.")
        k=max(len(fill),len(spoken))
        for z in range(k): part+=fill[z:z+1]+spoken[z:z+1]
        out.append('\n'.join(part+["ASSISTANT: That's it for today, all tests pass.","USER: Thanks."]))
    return '\n\n'.join(out)+'\n'
def main():
    one=build();n=one.count('===== session');two=build(21202,ITEMS2,n+1,3,1)
    for name,text,items in (('session.log',one,ITEMS),('session2.log',two,ITEMS2)):
        f=HERE/name
        if '--check' in sys.argv: assert f.read_text()==text and all(text.count(i[2])==1 for i in items);print(name,'matches, every item is in it once')
        else: f.write_text(text);print(name,text.count('===== session'),'sessions',len(items),'items',len(text)//4,'tokens')
if __name__=='__main__': main()

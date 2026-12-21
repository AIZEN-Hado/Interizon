import json,re
from adjacent72 import adjacent,ANON,KNOWN,measure
ROSTER={'Mira','Noel'}

def roster(text,actor,start):
    name,status=adjacent(text,actor,start)
    if status=='report' and name not in ROSTER:
        name='?'
    return name,status

def filtered(text,actor,start):
    name,status=roster(text,actor,start)
    if status=='report' and re.search(r'\b(?:noticed|observed|spotted|found|saw)\b',text,re.I):
        return '?',status
    return name,status

UNSEEN=[
    '“I like tea,” {other} spotted on a billboard.',
    '“I like tea,” {other} discovered on a label.',
    'Somebody whispered to {other}, “I like tea.”',
    'A stranger answered {other}, “I like tea.”',
]
REPORT=[
    '{other} explained, “I like tea.”',
    '“I like tea,” {other} added.',
    '{other} noticed the sign and said, “I like tea.”',
    '“I like tea,” {other} said after she spotted the kettle.',
]
if __name__=='__main__':
    print(json.dumps({f.__name__:[measure(f,KNOWN),measure(f,ANON,True),
                    measure(f,REPORT),measure(f,UNSEEN,True)] for f in (adjacent,roster,filtered)}))

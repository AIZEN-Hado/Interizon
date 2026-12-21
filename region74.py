import re,json
from roster73 import roster,filtered,REPORT,UNSEEN,measure
from adjacent72 import PRE,POST

def scoped(text,actor,start):
    name,status=roster(text,actor,start)
    if status!='report' or name=='?':
        return name,status
    s=text.replace('“','"').replace('”','"')
    left=s.rfind('"',0,start)
    right=s.find('"',start)
    for match in (PRE.search(s[:left]),POST.search(s[right+1:]) if right>=0 else None):
        if match and re.search(r'\b(?:noticed|observed|spotted|found|saw)\b',match[0],re.I):
            return '?',status
    return name,status

YES=['“I like tea,” {other} remarked as she observed the crowd.',
     '“I like tea,” {other} explained when he noticed the menu.']
NO=['“I like tea,” {other} observed on the poster.',
    '“I like tea,” {other} copied from a sign.']
if __name__=='__main__':
    print(json.dumps({f.__name__:[measure(f,REPORT),measure(f,UNSEEN,True),
                 measure(f,YES),measure(f,NO,True)] for f in (filtered,scoped)}))

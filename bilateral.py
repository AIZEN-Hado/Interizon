import re,json,sys
from licensed import licensed,compare,PAT
from scope import gate,audit,preference,INVALID
from transfer_scope import SUFFIX

def bilateral(text,actor,t,pol=None,src='self'):
    s=' '.join(text.replace('’',"'").split()).rstrip('!.')
    if not actor or re.search(r'\b(?:kidding|kidding aside|example|sentence|joke|not really|sarcastic|pretending|according to|like this|like that|but also|guess|quote|hypothetical|lying|believes|claimed)\b|\b(?:thinks?|doubt|wrote|claims?|pretend|said|says|never|if|would|unless)\b',s,re.I):return None
    if re.search(r'\b(?:thought|idea) [A-Z][a-z]+$',s):return None
    low=s.casefold()
    if re.fullmatch(r"my favou?rite(?: \w+)? is .+",low):
        return preference(s,actor,t,pol,src)
    m=PAT.search(low)
    if not m:return None
    prefix=low[:m.start()]
    if re.search(r"(?:, (?:but|and) |\bwhy |\breasons )$",prefix):
        if re.search(r'[?"]',s):return None
        return gate(low[m.start():],actor,t,pol,src)
    return licensed(s,actor,t,pol,src)

def bench(path,patterns):
    return dict(audit={f.__name__:audit(f,patterns) for f in (preference,gate,licensed,bilateral)},
                sentences=[compare(path,n,name,(preference,gate,licensed,bilateral)) for n,name in
                           [(400,'span_gold.json'),(600,'transfer_gold.json')]])
if __name__=='__main__':print(json.dumps(bench(sys.argv[1],INVALID+SUFFIX)))

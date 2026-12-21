import re
from spans import spans
from bilateral import bilateral
def admit(text,a,t):
    s=text.casefold().replace('’',"'").strip().rstrip('.!')
    x=bilateral(text,a,t)
    if not x:
        p,_=spans(text,a)
        if not p:return None,'U'
        x=p[0]
    target=x[0][2]
    if re.search(r'\b(?:this|those|these|that one)\b',target) or s.startswith('as i like to say'):
        return x,'P'
    head,_,tail=s.rpartition(target)
    if not _ or re.search(r'\b(?:claims?|assume|writes?|and i|thinks?|doubt|suppose|believe|said|told)\b',head):
        return x,'P'
    if not re.search(r"(?:^|, |\bwhy |\bsince |\bexcept |\bmy )(?:i(?:'m|\b)|love (?:of|for)|favou?rite)",head):
        return x,'P'
    tail=tail.strip()
    ok=not tail or re.match(r"^(?:too$|so much\b|, (?:they |so |but i |and they )|[-—] (?:like |because |especially ))",tail)
    return x,'D' if ok else 'P'

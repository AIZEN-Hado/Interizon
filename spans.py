"""Experimental span proposals. Never enable production writes."""
import re,json,sys
from pathlib import Path
from preference import preference,clause,revised,BLOCK
from pref_sample import sample

PAT=re.compile(r"\bi (?:(?:do |still |also |really |absolutely |just |especially |always |personally )*)(love|like|enjoy|hate|dislike|don't like|don't enjoy|do not like|no longer like|prefer) |\bi(?:'m| am|'ve been) (?:(?:so|really|totally|a big|a|super) )*(into|fond of|fan of|passionate about|obsessed with) |\bmy (love for|love of|passion for) ")
def spans(text,actor):
    s=' '.join(text.casefold().replace('’',"'").split()).rstrip('.!')
    if BLOCK.search(s) or re.search(r'\b(?:never|lie|lying|pretended|lied|denied)\b',s):return [],False
    m=PAT.search(s)
    if not m:
        x=preference(text,actor,0)
        return ([x],False) if x else ([],False)
    tail=s[m.end():]
    verb=next(x for x in m.groups() if x)
    sign=2 if verb in ('hate','dislike') or "n't" in verb or 'not ' in verb or 'no longer' in verb else 1
    full=re.split(r' - |[;—]| (?:because|but|since|although|and i|and it|and they|and love|and enjoy)\b',tail)[0].strip()
    short=full.split(',')[0]
    clean=re.split(r' (?:so much|too|right now|these days|especially|as well|a lot|recently|lately)\b',short)[0]
    if not clean or re.search(r"^(it|this|these|that|those|them|you|her|him|how|when|not|what|nothing|no|something|everything|anything)\b|^(to|a|the|all|so|both)$|\b(them|it|these|those)\b",clean):return [],False
    options=[]
    for x in [clean,short,full,clean.split(' and ')[0]]:
        f=(('pref',actor,x),sign)
        if x and f not in options:options.append(f)
    safe=not m[3] and len(clean.split())<=14 and not re.search(r'[.:]|, (?!but |so |i |it|they|that|especially|and i )',full)
    return options[:3],safe

def run(path):
    data=sample(path,True)
    assert len(data)==1322
    gold={int(k):v for k,v in json.loads(Path('span_gold.json').read_text()).items()}
    assert set(gold)<=set(range(400,600))
    scores={}
    for i in range(400,600):
        *_,actor,s=data[i]
        g=gold.get(i)
        y=(('pref',actor,g.lstrip('!')),2 if g.startswith('!') else 1) if g else None
        p,safe=spans(s,actor)
        controls=list(dict.fromkeys(v for f in (preference,clause,revised) if (v:=f(s,actor,0))))
        for name,x in [('v1',controls[:1] if preference(s,actor,0) else []),('union',controls),('top1',p[:1]),('top3',p),('accepted',p[:1] if safe else [])]:
            d=scores.setdefault(name,dict(gold=len(gold),proposals=0,hit=[],miss=[],wrong=[],absent=[]))
            d['proposals']+=len(x)
            if y in x:d['hit'].append(i)
            elif x:d['wrong'].append(i)
            if y and y not in x:d['miss'].append(i)
            if y and not x:d['absent'].append(i)
    return scores
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),indent=1))

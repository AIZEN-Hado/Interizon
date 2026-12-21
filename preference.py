"""Opt-in, one sentence per journal row. Preserve actor identifiers verbatim."""
import re,unicodedata
from branch import POS,NEG,Ledger
BLOCK=re.compile(r'[?"“”]|(?:^|\s)[‘\x27]|\b(?:if|unless|suppose|imagine|wish|maybe|might|said|says|told|asked|claims?|quoted|pretend|joking|sarcasm|whether|would|could|used to|once|back then)\b')
PREF=re.compile(r"^(?:(?:yeah|wow|well|actually|honestly|and|but|so),? )*(?:i (?:(?:really|also|just|absolutely|always|especially) )*(?P<verb>love|like|enjoy|adore|hate|dislike|don't like|do not like|don't enjoy|do not enjoy|no longer like|no longer enjoy)|i'm (?:a (?:big )?fan of|fond of|keen on|passionate about|into)|my favou?rite(?: \w+)? is|i've always had a love for) (?P<target>.+)$")
def preference(text,actor,t,pol=None,src='self'):
    s=' '.join(unicodedata.normalize('NFKC',text).casefold().replace('’',"'").split())
    if not actor or BLOCK.search(s):return None
    m=PREF.fullmatch(s.rstrip('.!'))
    if not m:return None
    target=re.split(r', |; |[-–—] | (?:because|but|so that|and i|and it|since|although)\b',m['target'])[0].strip()
    if not target or len(target.split())>14 or re.search(r'[.!:]|^(?:it|that|this|them|those|these|you|him|her|when|how|what|not|nothing|no|to be honest)\b',target):return None
    sign=POS if m['verb'] in (None,'love','like','enjoy','adore') else NEG
    if pol is not None and pol!=sign:return None
    return ('pref',actor,target),sign

class PreferenceLedger(Ledger):
    encoder=staticmethod(preference)

def revised(text,actor,t,pol=None,src='self'):
    s=' '.join(unicodedata.normalize('NFKC',text).casefold().replace('’',"'").split())
    s=re.sub(r", 'cause .*","",s)
    if BLOCK.search(s) or re.search(r'\b(?:never|not really|no longer a|lost|forgot|used to|fake|despite|denied|doubt)\b',s):return None
    s=s.rstrip('.!')
    if re.search(r'[.!;]',s):return None
    # Rewrite explicit possessives and inverted favorite constructions.
    patterns=[
        r"(.+?) is my favou?rite",
        r"i've been into (.+?) since .+",
        r".*?\bmy (?:love|loves|passion) (?:of|for) (.+?)(?: and how .*| even more| into .*| so .*|$)",
        r".*?\bmy (\w+ing) passion .+",
        r".*?\bi'm passionate about (.+?) so .+",
    ]
    for pattern in patterns:
        m=re.fullmatch(pattern,s)
        if m:
            s='i like '+m[1]
            break
    else:
        s=re.sub(r"^(?:.*?, but |(?:.*? )?(?:why|how much) |you know )(?=i )","",s)
    val=preference(s,actor,t,pol,src)
    if not val:return None
    target=val[0][2]
    if target in ('to','a','the','all','both','so','too','something','more','everything','anything','doing it'):return None
    if re.search(r'\b(?:instead|except|rather than|as much as|only if|or not)\b',target):return None
    return val

class RevisedLedger(Ledger):
    encoder=staticmethod(revised)

def clause(text,actor,t,pol=None,src='self'):
    s=' '.join(unicodedata.normalize('NFKC',text).casefold().replace('’',"'").split())
    if BLOCK.search(s) or re.search(r"[.!;]\s|\b(?:never|lied|pretended|denied)\b",s):return None
    m=re.search(r"(?:^| - |, (?:but |even though )?|\b(?:because|why|how much) )(i(?:'m|\b) .+)",s)
    if not m:return None
    s=re.sub(r"^i (?:still|do|especially|personally|absolutely|particularly|definitely) (?=like |love |enjoy |hate )","i ",m[1])
    s=re.sub(r"^i'm (?:really|totally|so) into ","i'm into ",s)
    if re.search(r", (?!and i\b|but |it[' ]|that[' ]|especially |so |i |they )",s):return None
    val=preference(s,actor,t,pol,src)
    if not val:return None
    target=val[0][2]
    if re.search(r"\b(?:this|that one|them|those|these|it|something|anything|everything|too|instead|except)\b|^(?:to|a|the|all|both|so|more)$",target):return None
    return val

class ClauseLedger(Ledger):
    encoder=staticmethod(clause)

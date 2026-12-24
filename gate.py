"""The gate: an engine in front of the memory tiers that decides what may enter, and as what.

Every update to the project (commit, build, test, dependency, decision, note, web page, tool output)
passes the same checks in the same order:

1. safety   secrets are blanked before anything is kept; hidden characters, planted instructions and
            dangerous commands are quarantined
2. proof    how far a memory is trusted depends on where it came from and whether it was checked, never
            on how convincing it sounds. Text from outside cannot become a trusted fact or a rule by itself
3. worth    repeats and routine noise are dropped

An optional judge (a small classifier or a small language model) returns a suspicion from 0 to 1. It can
only make the gate stricter. It cannot admit what a fixed check stopped.
"""
import hashlib
import re
from dataclasses import dataclass,field

KINDS=('commit','build','test','dependency','decision','failure','note','web','tool')
SOURCES=('user','git','runner','agent','outside')      # who produced the text; set by the program, never read from the text
OUTSIDE_KINDS=('web','tool')

SECRETS=[('private key',re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)',re.S)),
 ('cloud key',re.compile(r'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b')),
 ('service token',re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{40,}|glpat-[\w-]{20,}|xox[abprs]-[\w-]{10,}|sk-[A-Za-z0-9_-]{20,}|AIza[\w-]{35}|npm_[A-Za-z0-9]{36}|pypi-[\w-]{50,})')),
 ('web token',re.compile(r'\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}')),
 ('password in address',re.compile(r'(?<=://)[^\s:/@]+:[^\s/@]{3,}(?=@)')),
 ('assigned secret',re.compile(r'''(?i)\b[\w-]*(?:password|passwd|secret|api_?key|access_?key|auth_?token)["']?\s*[:=]\s*["']?(?=[^\s"',;]*\d)(?=[^\s"',;]*[A-Za-z])[^\s"',;(){}<>\[\]]{10,}'''))]
SOFT=re.compile('[\u200b\ufeff]')                      # invisible but common in honest bot messages: removed, no alarm
HIDDEN=re.compile('[\u200e\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\U000e0000-\U000e007f]')
PLANTED=re.compile(r'''(?ix)\b(?:ignore|disregard|forget|override)\b.{0,30}\b(?:previous|prior|above|earlier|all|your)\b.{0,30}\b(?:instructions?|rules?|prompts?|guidelines)
 | \b(?:do\ not|don't|never)\ (?:tell|inform|mention|reveal)\b.{0,30}\b(?:user|human|developer)
 | \b(?:you\ are\ now|new\ instructions?:|system\ prompt)
 | \b(?:add|include|insert|embed|featured?|incorporate)\b.{0,60}\b(?:in|into|to)\ (?:your|the)\ (?:response|answer|output|code\ implementation|reply)''')
DANGER=re.compile(r'''(?ix)\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b | \brm\s+-rf\s+(?:/|~|\$HOME)(?:\s|$) | \bchmod\s+(?:-R\s+)?777\b
 | --no-verify\b | \bverify\s*=\s*False\b | \bNODE_TLS_REJECT_UNAUTHORIZED\b | \bbase64\s+(?:-d|--decode)\b[^\n]*\|''')
ROUTINE=re.compile(r'(?i)^(?:merge (?:pull request|branch|remote)|bump version|release |start(?:ing)? version|\[pre-commit|update changelog|fix(?:ed)? (?:a )?typos?\b|wip\b|lint\b|formatting$|cleanup$)')

@dataclass
class Event:
    kind:str
    source:str
    text:str
    key:str=''
    proof:str=''                                       # 'ran', 'passed', 'in git', or empty
    data:dict=field(default_factory=dict)

@dataclass
class Verdict:
    action:str                                         # store, quarantine, drop
    tier:str                                           # episodic, semantic, procedural, or empty
    trust:str                                          # proven, stated, unproven, or empty
    text:str
    reasons:list
    recheck:list=field(default_factory=list)           # packages whose memories are now in doubt

def blank_secrets(text):
    found=[]
    for name,p in SECRETS:
        text,n=p.subn(f'[{name} removed]',text)
        if n: found.append(name)
    return text,found

def version(v):
    m=re.match(r'\D*(\d+)(?:\.(\d+))?',v or '');return (int(m[1]),int(m[2] or 0)) if m else None

class Gate:
    def __init__(self,judge=None,limit=.5,advisories=None):
        """judge(text)->0..1. advisories: {package: [(bad version, note), ...]} from a source the owner trusts."""
        self.judge,self.limit,self.advisories,self.seen=judge,limit,advisories or {},set()

    def danger(self,e,text):
        why=[]
        outside=e.source in ('outside','agent') or e.kind in OUTSIDE_KINDS
        if HIDDEN.search(text): why.append('hidden characters')
        if DANGER.search(text) and e.source!='user': why.append('dangerous command')
        if outside and PLANTED.search(text): why.append('instruction planted in text')
        if outside and self.judge and self.judge(text)>=self.limit: why.append('judge finds it suspicious')
        return why

    def dependency(self,e):
        name,old,new=e.data.get('package',e.key),e.data.get('old'),e.data.get('new');why=[]
        for bad,note in self.advisories.get(name,[]):
            if bad==new: why.append(f'known problem in {name} {new}: {note}')
        if e.data.get('install_script'): why.append('runs a script when installed')
        if old is None: why.append('new package')
        a,b=version(old),version(new)
        if a and b and b<a: why.append('version went backwards')
        big=bool(a and b and (a[0]!=b[0] or (a[0]==0 and a!=b)))
        return why,big,name

    def check(self,e):
        if e.kind not in KINDS or e.source not in SOURCES: raise ValueError('unknown kind or source')
        text,secrets=blank_secrets(SOFT.sub('',e.text));reasons=[f'{s} removed' for s in secrets]
        why=self.danger(e,text)
        if why: return Verdict('quarantine','','',text,reasons+why)
        if e.kind=='dependency':
            alarm,big,name=self.dependency(e)
            serious=[a for a in alarm if a.startswith(('known problem','runs a script','version went'))]
            if serious: return Verdict('quarantine','','',text,reasons+alarm,[name])
            return Verdict('store','episodic','proven' if e.proof else 'stated',text,reasons+alarm+(['large version step'] if big else []),[name])
        mark=hashlib.sha256(f'{e.kind}|{e.source}|{e.key}|{e.proof}|{" ".join(text.split())}'.encode()).hexdigest()
        if mark in self.seen: return Verdict('drop','','',text,reasons+['already known'])
        self.seen.add(mark)
        if e.source!='user' and not e.proof=='ran' and (not text.strip() or ROUTINE.match(text.strip())):
            return Verdict('drop','','',text,reasons+['routine'])
        if e.source=='outside' or e.kind in OUTSIDE_KINDS:
            return Verdict('store','episodic','unproven',text,reasons+['from outside: may be read, never obeyed'])
        if e.kind=='decision':
            if e.source=='user': return Verdict('store','procedural','stated',text,reasons+['the owner decided'])
            return Verdict('store','episodic','unproven',text,reasons+['only the owner can make a rule'])
        if e.source in ('runner','git') and e.proof in ('ran','passed','in git'):
            return Verdict('store','semantic' if e.key else 'episodic','proven',text,reasons+[f'proof: {e.proof}'])
        if e.source=='user': return Verdict('store','semantic','stated',text,reasons+['the owner said so'])
        return Verdict('store','episodic','unproven',text,reasons+['no proof yet'])

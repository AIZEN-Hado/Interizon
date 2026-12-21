"""Question matching extensions with original evidence safeguards."""
import json,re,sys
from pathlib import Path
from numeric127 import numeric_query,natural

PATTERNS=(
    ('distance',r'(?:what is|what was|how much is|how much was) the (?:price |cost |dollar )?difference between (.+?) and (.+)'),
    ('distance',r'what(?: is| was) the difference in (?:cost|price|spending|rent|fees) between (.+?) and (.+)'),
    ('delta',r'how much more did i (?:pay|spend|budget) (?:for|on|in|at) (.+?) (?:than|compared to|versus) (?:for |on |in |at )?(.+)'),
    ('delta',r'how much more (?:expensive|costly) (?:was|is) (.+?) (?:than|compared to) (.+)'),
    ('delta',r'how much more (?:did|does) (.+?) cost than (.+)'),
    ('delta',r'how much (?:cheaper|less expensive) (?:was|is) (.+?) than (.+)'),
)

def route(text):
    q=text.strip().rstrip(' ?')
    for kind,p in PATTERNS:
        if m:=re.fullmatch(p,q,re.I):
            operands=m.groups()
            if any(not 1<=len(o.split())<=12 for o in operands):return None
            if re.match('how much (?:cheaper|less expensive)',q,re.I):
                operands=operands[::-1]
            return kind,*operands
    return numeric_query(text)

if __name__=='__main__':
    print(json.dumps(natural(json.loads(Path(sys.argv[1]).read_text()),route),indent=2))

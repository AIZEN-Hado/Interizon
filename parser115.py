"""Full-match expansions that leave quoted and conditional claims pending."""
import json,re,sys
from pathlib import Path
from answers114 import WORD,parse,run

EXTRA=(
    (rf"({WORD}) (?:can't stand|cannot stand|can't bear|doesn't like) ({WORD})",
     lambda m:("pref",m[1],m[2],"no")),
    (rf"({WORD}) (?:is now|is) ({WORD})'s (?:favorite|favourite)",
     lambda m:("pref",m[2],m[1],"yes")),
    (rf"({WORD}) (?:prefers|enjoys|loves) ({WORD})",
     lambda m:("pref",m[1],m[2],"yes")),
    (rf"({WORD}) (?:handed|passed|lent) (?:the )?({WORD}) to ({WORD})",
     lambda m:("give",m[1],m[2],m[3])),
    (rf"(?:the )?({WORD}) was (?:given|passed|handed) to ({WORD}) by ({WORD})",
     lambda m:("give",m[3],m[1],m[2])),
    (r"strike report (\d+)",lambda m:("retract","","",int(m[1]))),
)
def expanded(text):
    original=parse(text)
    if original:
        return original
    text=text.casefold().strip().rstrip(".!")
    for pattern,convert in EXTRA:
        if match:=re.fullmatch(pattern,text):
            return convert(match)
    return None

if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(dict(original=run(data),expanded=run(data,expanded)),indent=2))

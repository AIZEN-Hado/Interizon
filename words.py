"""Words of a text or of code as lower-case stems, standard library only. The same splitting as find.py."""
import re

STOP=frozenset('the a an of to is in for and or if it this that be as by with on are from not will can which when at was were has have its into than then only also other see we i so but do does no now use used using should would instead make more some all any there they them their e g ie eg self none true false return def'.split())
CAMEL=re.compile(r'([a-z0-9])([A-Z])|([A-Z]+)([A-Z][a-z])')

def stem(w):
    for e in ('ing','ed','es','s'):
        if w.endswith(e) and len(w)-len(e)>=4: return w[:-len(e)]
    return w

def words(text):
    spaced=CAMEL.sub(lambda m:f'{m[1] or m[3]} {m[2] or m[4]}',text)
    return [w for w in (stem(x.lower()) for x in re.findall(r'[^\W\d_]+|\d+',spaced)) if w not in STOP and (len(w)>1 or w.isdigit())]

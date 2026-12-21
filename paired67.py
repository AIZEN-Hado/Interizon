from clause66 import evaluate, json
REPORTS = [
    ('{other} said "I am tired". I {verb} {target}', True),
    ('{other} said "I {verb} {target}". I am tired', False),
    ('I {verb} {target}. "I am tired", {other} replied', True),
    ('I am tired. "I {verb} {target}", {other} replied', False),
    ('{other} wrote about work, but I {verb} {target}', True),
    ('{other} wrote that I {verb} {target}, but I discussed work', False),
    ('I {verb} {target} and {other} claimed the prize', True),
    ('{other} claimed I {verb} {target} and won the prize', False),
]
CANCEL = [
    ('I take that back about work. I {verb} {target}',True),
    ('I {verb} {target}. I take that back',False),
    ('It is wrong to say I cook, but I {verb} {target}',True),
    ('It is wrong to say I {verb} {target}, but I cook',False),
    ('The claim about work is false. I {verb} {target}',True),
    ('The claim that I {verb} {target} is false. I work',False),
    ('I {verb} {target}. I cook. Scratch that',True),
    ('I cook. I {verb} {target}. Scratch that',False),
]
if __name__=='__main__':
    print(json.dumps([evaluate(group) for group in (REPORTS,CANCEL)],indent=2))

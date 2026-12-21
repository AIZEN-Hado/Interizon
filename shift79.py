from mentions78 import test,json
SHIFT=[
    ('{b} thinks I like {k}.', 'old'),
    ('{b} said that I like {k}.', 'old'),
    ("‘I like {k}’, {b} replied.",'old'),
    ('I like {k}! I withdraw that.', 'old'),
    ('I like {k}. “I hate {k},” {b} said. Scratch that.', 'new'),
    ('My answer is “I like {k}”.', 'new'),
    ('I like “{k}”.', 'new'),
    ('I might be wrong, but perhaps I like {k}.', 'conflict'),
]
if __name__=='__main__':print(json.dumps(test(SHIFT)))

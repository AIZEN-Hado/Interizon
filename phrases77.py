from medium77 import evaluate,PAIRS,json

CONTEXTS=[
    ('from the podium','from the newspaper'),
    ('from her apartment','from a wrapper'),
    ('on the radio','on the plaque'),
    ('on a livestream','on a receipt'),
    ('while facing the audience','while examining a banner'),
    ('while greeting a colleague','while examining an inscription'),
    ('as the crowd applauded','as the menu appeared'),
    ('as the children approached','as the subtitles flashed'),
]
def phrases(pair):
    for a,b in CONTEXTS:
        yield f'Priya {pair[0]} {a}','Priya'
        yield f'Priya {pair[1]} {b}','?'
if __name__=='__main__':
    print(json.dumps(evaluate([list(phrases(p)) for p in PAIRS])))

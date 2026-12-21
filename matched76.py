from relation75 import PAIRS,study,json

def matched(pair):
    say,read=pair
    for who in ['Noel','Priya']:
        for spoken,printed in [('from the doorway','from the brochure'),
                               ('on the phone','on the placard'),
                               ('while addressing Mira','while inspecting the label'),
                               ('as Mira listened','as the poster came into view')]:
            yield f'{who} {say} {spoken}',who
            yield f'{who} {read} {printed}','?'

if __name__=='__main__':
    print(json.dumps(study([list(matched(p)) for p in PAIRS])))

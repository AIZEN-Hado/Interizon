"""Evaluation of an explicit candidate for a previously known target."""
import json,re
from replay63 import benchmark

def recover(db, actor, target, t, known, evidence):
    pattern = re.compile(r"\bi\s+(?P<verb>like|hate|love|dislike|enjoy)\s+(?P<target>"
                         + re.escape(target) + r")(?!\w)", re.I)
    rows = db.db.execute("""
        SELECT id,t,src,raw FROM journal j
        WHERE actor=? AND t<=? AND id<=? AND retract IS NULL
        AND NOT EXISTS(SELECT 1 FROM journal r WHERE r.retract=j.id AND r.id<=? AND r.t<=?)
    """, (actor,t,known,known,t))
    by_id = {e['ingestion']:e for e in evidence}
    for i, valid, source, raw in rows:
        matches = list(pattern.finditer(raw))
        if len(matches) != 1:
            continue
        match = matches[0]
        by_id[i] = dict(ingestion=i, time=valid, source=source, text=raw,
                        span=match.span('target'), surface=match['target'],
                        sign=2 if match['verb'].lower() in ('hate','dislike') else 1)
    return sorted(by_id.values(), key=lambda e: (e['time'],e['ingestion']), reverse=True)

FRESH64 = [
    ('I should add, ', 'The inscription states, ', ' with a dash of cinnamon', ' — those are her words'),
    ('For the record, ', 'My editor suggested, ', ', and the flavor is wonderful', ', he claimed'),
    ('Sure, ', 'The singer repeats, ', ' right after lunch', ' — remove that last bit'),
    ('Agreed, ', 'In the opening scene, ', ', which goes well with milk', ', or so she guessed'),
    ('One more thing, ', 'Our guide recalled, ', ' when it is served hot', ' — reading out the dialogue'),
    ('Yes indeed, ', 'The storyteller begins, ', ', even without sugar', ', people keep saying'),
    ('On second thought, ', 'In the audition, ', ' regardless of the weather', ' — disregard my last words'),
    ('Okay, ', 'Her note says, ', ', particularly late at night', ', according to the script'),
]
if __name__ == '__main__':
    print(json.dumps(benchmark(FRESH64,recover),indent=2))

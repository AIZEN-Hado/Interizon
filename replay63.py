"""Fresh scope forms. Compare supplied and extracted boundaries."""
import json
from collections import Counter
from itertools import product
from binding58 import Bound
from conflict55 import fields, norm, resolve, decide
from scope62 import combine, examples, fit, FAMILIES

FRESH = [
    ('To be honest, ', 'My sister remarked, ', ' whenever I get the chance', ' — off the record, that was an impression'),
    ('Certainly, ', 'In the screenplay, ', ', which I have tried repeatedly', ', my neighbor alleged'),
    ('Right, ', 'My friend announced, ', ', and that has not changed', ' — retract those words'),
    ('For my part, ', 'The actor recited, ', ' for its mellow flavor', ', according to my cousin'),
    ('Personally, ', 'The dialogue goes, ', ' after dinner', ' — merely a rehearsal'),
    ('Indeed, ', 'My coworker insists, ', ', even on a busy day', ', or so it is rumored'),
    ('To clarify, ', 'In his version, ', ' when the weather is cold', ' — quoting my character'),
    ('Yes, ', 'The narrator reads, ', ', and I always will', ', was the line he gave me'),
]

def models():
    left, right = examples(range(len(FAMILIES)))
    typed = fit(left + right, 'typed')
    word_left, word_right = fit(left, 'word'), fit(right, 'word')
    return {
        'typed65': lambda l, r: combine(typed(l), typed(r), .65),
        'word65': lambda l, r: combine(word_left(l), word_right(r), .65),
        'word50': lambda l, r: combine(word_left(l), word_right(r), .5),
    }

def benchmark(families=FRESH, recover=None):
    rows = [(l, r, a and b) for p, n, x, y in families
            for (l, a), (r, b) in product([('', True), (p, True), (n, False)],
                                         [('', True), (x, True), (y, False)])]
    out = {}
    funcs = models()
    for mode in ('provisional', 'bilateral', 'intersect'):
        db = Bound(':memory:', mode)
        for j, (left, right, valid) in enumerate(rows):
            actor, other = ('Ada', 'Ben') if j % 2 else ('Ben', 'Ada')
            target = f'food{j}'
            old_verb, new_verb, old_sign = ('like', 'hate', 1) if j % 2 else ('hate', 'like', 2)
            old = db.add(actor, 1, 'first', f'I {old_verb} {target}')
            upd = db.add(actor, 5, 'next', f'{left}I {new_verb} {target}{right}')
            late = db.add(actor, 3, 'late', f'I {old_verb} {target}')
            db.add(other, 6, 'other', f'I {new_verb} {target}')
            withdrawal = db.add(actor, 7, 'withdraw', 'withdraw', upd)
            for stage, t, known, prior in [('online', 6, upd, old), ('late', 6, withdrawal, late),
                                          ('history', 4, withdrawal, late), ('withdrawn', 7, withdrawal, late)]:
                changed = valid and stage in ('online', 'late')
                gold = (upd, 3-old_sign) if changed else (prior, old_sign)
                answers = {}
                if mode == 'provisional':
                    evidence = db.evidence(actor, target, t, known)
                    for name, fn in funcs.items():
                        answers[name] = resolve(evidence, lambda e: fn(*fields(e)))
                        oracle = list(evidence)
                        if stage in ('online', 'late'):
                            oracle = [dict(ingestion=upd, sign=3-old_sign)] + [
                                e for e in oracle if e['ingestion'] != upd]
                        answers[name+'_supplied'] = resolve(
                            oracle, lambda e: fn(norm(left), norm(right)) if e['ingestion']==upd else True)
                    answers['table'] = resolve(evidence, decide)
                    if recover:
                        recovered = recover(db,actor,target,t,known,evidence)
                        for name, fn in funcs.items():
                            answers[name+'_recovered'] = resolve(recovered, lambda e: fn(*fields(e)))
                else:
                    state, sign, ref = db.read(actor, target, t, known)
                    answers[mode] = state, sign, (ref,)
                for name, (state, sign, refs) in answers.items():
                    key = ('new' if changed else 'old') + '_'
                    label = ('hit' if gold == (refs[0], sign) else 'wrong') if state == 'D' else state
                    out.setdefault(stage, {}).setdefault(name, Counter())[key+label] += 1
        db.db.close()
    return out

if __name__ == '__main__':
    print(json.dumps(benchmark(), indent=2))

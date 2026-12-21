"""Leave one wording family out, with identical prefix/suffix inputs."""
import json
import re
from collections import Counter
from itertools import product
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from conflict55 import norm, bench, fields

FAMILIES = [
    ('Honestly, ', 'My brother muttered, ', ' because it helps', ' — ignore that'),
    ('Actually, ', 'The line reads, ', ' since it tastes good', ' — cancel that'),
    ('Well, ', 'My teammate texted, ', ' especially in summer', ', she recited'),
    ('Yeah, ', 'In her own words, ', ' on Sundays', ', he speculates'),
    ('Also, ', 'In the play, ', ', and I drink it daily', ' — only in my novel'),
    ('So, ', 'She whispered, ', ', which helps me relax', ' - reading a script aloud'),
    ('Wow, ', 'The fictional narrator declares, ', ', now that I have tried it', ', or so he imagined'),
    ('But, ', 'He replied, ', ', more than ever', ' — I take that back'),
]

def examples(indices):
    left = [('', True)]
    right = [('', True)]
    for i in indices:
        p, n, a, b = FAMILIES[i]
        left.extend([(norm(p), True), (norm(n), False)])
        right.extend([(norm(a), True), (norm(b), False)])
    return left, right

def types(text):
    words = text.split()
    first = words[0] if words else ''
    return {
        'empty': not words, 'one_token': len(words) == 1,
        'has_first_person': bool({'i', 'me', 'my'} & set(words)),
        'has_third_person': bool({'he', 'she', 'they', 'her', 'his', 'their'} & set(words)),
        'starts_possessive': first in {'my', 'her', 'his', 'their'},
        'starts_preposition': first in {'in', 'on', 'at', 'by', 'before', 'after'},
        'starts_subordinator': first in {'because', 'since', 'as', 'which', 'that'},
        'starts_conjunction': first in {'and', 'or', 'but'},
        'has_imperative_object': 'that' in words and words[-1] == 'that',
    }

def fit(rows, kind):
    texts, labels = zip(*rows)
    if kind == 'table':
        return dict(rows).get
    if kind == 'typed':
        vec = DictVectorizer()
        transform = lambda items: [types(s) for s in items]
    else:
        vec = TfidfVectorizer(analyzer=kind, ngram_range=(2, 4) if kind == 'char' else (1, 1))
        transform = list
    clf = LogisticRegression(C=4, solver='liblinear', random_state=62)
    clf.fit(vec.fit_transform(transform(texts)), labels)

    def predict(text):
        if not text:
            return True
        return float(clf.predict_proba(vec.transform(transform([text])))[0, 1])
    return predict

def combine(left, right, cut):
    if any(x is not None and x < 1-cut for x in (left, right)):
        return False
    if all(x is not None and x >= cut for x in (left, right)):
        return True
    return None

def classify(cut=.5):
    scores = {}
    for held in range(len(FAMILIES)):
        train_left, train_right = examples(i for i in range(len(FAMILIES)) if i != held)
        test_left, test_right = examples([held])
        for name in ['table', 'word', 'char', 'typed', 'literal']:
            out = scores.setdefault(name, Counter())
            if name == 'typed':
                pooled = fit(train_left + train_right, name)
                p = q = pooled
            elif name != 'literal':
                p, q = fit(train_left, name), fit(train_right, name)
            for (left, a), (right, b) in product(test_left, test_right):
                valid = a and b
                decision = True if name == 'literal' else combine(p(left), q(right), cut)
                bucket = ('valid' if valid else 'invalid') + '_' + str(decision)
                out[bucket] += 1
    return scores

if __name__ == '__main__':
    print(json.dumps({'threshold_50': classify(), 'threshold_65': classify(.65)}, indent=2))

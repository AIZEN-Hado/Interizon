"""Closed entity inventory. Extract (predicate, agent, patient, asserted).
Only training records supply the verb dictionary. No dense embeddings.
"""
import re
from collections import defaultdict

def grams(word):
    w = "^" + word + "$"
    return {w[i:i+3] for i in range(len(w)-2)}

class Grounder:
    def __init__(self, examples, names):
        self.names = set(names)
        self.lexicon = {}
        for word, predicate in examples:
            if word in self.lexicon and self.lexicon[word] != predicate:
                raise ValueError("Ambiguous lexicon")
            self.lexicon[word] = predicate
        self.features = {w: grams(w) for w in self.lexicon}

    def match(self, word, fuzzy):
        if word in self.lexicon:
            return self.lexicon[word]
        if not fuzzy or len(word) < 5:
            return None
        g = grams(word)
        scores = defaultdict(float)
        for w, f in self.features.items():
            label = self.lexicon[w]
            scores[label] = max(scores[label], len(f & g)/len(f | g))
        best, second = sorted(scores, key=scores.get, reverse=True)[:2]
        if scores[best] >= .42 and scores[best]-scores[second] >= .15:
            return best
        return None

    def parse(self, text, fuzzy=True):
        words = re.findall("[a-z]+", text.lower())
        if "?" in text or set(words) & {"if","might","maybe","whether","allegedly"}:
            return None
        roles = [(i,w) for i,w in enumerate(words) if w in self.names]
        if len(roles) != 2:
            return None
        hits = [(i,self.lexicon[w]) for i,w in enumerate(words) if w in self.lexicon]
        if not hits and fuzzy:
            hits = [(i,p) for i,w in enumerate(words) if w not in self.names
                    and (p := self.match(w,True))]
        if len(hits) != 1:
            return None
        (i,a),(j,b) = roles
        v,p = hits[0]
        if not i < v < j:
            return None
        if "by" in words[v+1:j]:
            a,b = b,a
        return p,a,b,not bool({"never","not"} & set(words[:v]))

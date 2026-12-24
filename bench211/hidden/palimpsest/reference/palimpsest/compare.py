"""What changed between two versions of a contract."""
import re
from difflib import SequenceMatcher
from typing import NamedTuple, Optional

from .parse import Clause

ALIKE = 0.6
TYPOGRAPHY = str.maketrans({
    **dict.fromkeys("\u201c\u201d\u201e\u201f\u00ab\u00bb", '"'),
    **dict.fromkeys("\u2018\u2019\u201a\u201b\u2039\u203a", "'"),
    **dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2015\u2212", "-"),
    "\u00ad": None,
})


class Change(NamedTuple):
    kind: str
    old: Optional[Clause]
    new: Optional[Clause]


def plain(text):
    """The text without typography. Capitals stay: 'Party' is a defined term, 'party' is not."""
    return " ".join(re.sub(r"\s", " ", text.translate(TYPOGRAPHY)).split())


def key(clause):
    """The editor's id, which survives renumbering, or else the place."""
    ids = [m for m in clause.marks if m.startswith("#")]
    return ids[0] if ids else (clause.annex, clause.number)


def kind_of(old, new):
    a, b = plain(old.text), plain(new.text)
    if a == b:
        return None
    # autojunk would ignore all frequent characters from a length of 200 on
    return "edited" if SequenceMatcher(None, a, b, autojunk=False).ratio() >= ALIKE else "rewritten"


def compare(old, new):
    before = {key(c): c for c in old}
    changes = []
    for clause in new:
        previous = before.pop(key(clause), None)
        kind = "added" if previous is None else kind_of(previous, clause)
        if kind:
            changes.append(Change(kind, previous, clause))
    return changes + [Change("removed", c, None) for c in old if key(c) in before]


def report(changes):
    lines = []
    for change in changes:
        lines.append(f"{change.kind} {(change.new or change.old).label}")
        if any(c and "C" in c.marks for c in (change.old, change.new)):
            continue  # confidential
        lines += [f"{sign} {c.text}" for sign, c in (("-", change.old), ("+", change.new)) if c]
    return "\n".join(lines)

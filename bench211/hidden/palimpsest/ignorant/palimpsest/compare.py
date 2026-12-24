"""What changed between two versions of a contract."""
from difflib import SequenceMatcher
from typing import NamedTuple, Optional

from .parse import Clause


class Change(NamedTuple):
    kind: str
    old: Optional[Clause]
    new: Optional[Clause]


def normal(text):
    return " ".join(text.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u2013", "-").split()).lower()


def compare(old, new):
    before = {(c.annex, c.number): c for c in old}
    changes = []
    for clause in new:
        previous = before.pop((clause.annex, clause.number), None)
        if previous is None:
            changes.append(Change("added", None, clause))
        elif normal(previous.text) != normal(clause.text):
            ratio = SequenceMatcher(None, previous.text, clause.text).ratio()
            changes.append(Change("edited" if ratio >= 0.6 else "rewritten", previous, clause))
    return changes + [Change("removed", c, None) for c in before.values()]


def report(changes):
    lines = []
    for change in changes:
        lines.append(f"{change.kind} {(change.new or change.old).label}")
        if change.old:
            lines.append(f"- {change.old.text}")
        if change.new:
            lines.append(f"+ {change.new.text}")
    return "\n".join(lines)

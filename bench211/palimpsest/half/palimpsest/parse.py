"""From the export to a list of clauses."""
import re
from typing import NamedTuple

START = re.compile(r"(\d+(?:\.\d+)*)\s+(\S.*)$")
ANNEX = re.compile(r"ANNEX ([A-Z])\b")
MARK = re.compile(r"\[(C)\]|\{(#\w+)\}")


class ParseError(Exception):
    pass


class Clause(NamedTuple):
    annex: str
    number: str
    text: str
    marks: tuple = ()

    @property
    def label(self):
        """'3.1' in the main part, 'A/3.1' in an annex."""
        return f"{self.annex}/{self.number}" if self.annex else self.number


def finish(annex, number, lines):
    text, marks = " ".join(" ".join(lines).split()), []

    def collect(m):
        marks.append(m[1] or m[2])
        return " "

    text = " ".join(MARK.sub(collect, text).split())
    return Clause(annex, number, text, tuple(marks))


def parse(text):
    clauses, seen = [], set()
    annex, number, lines = "", None, []

    def close():
        if number is not None:
            if (annex, number) in seen:
                raise ParseError(f"clause {Clause(annex, number, '').label} is there twice")
            seen.add((annex, number))
            clauses.append(finish(annex, number, lines))

    for line in text.splitlines():
        line = line.strip()
        if m := ANNEX.match(line):
            close()
            annex, number, lines = m[1], None, []
        elif m := START.match(line):
            close()
            number, lines = m[1], [m[2]]
        elif number is not None:
            lines.append(line)
    close()
    return clauses

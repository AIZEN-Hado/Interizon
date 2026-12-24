"""From the export to a list of clauses."""
import re
from typing import NamedTuple

START = re.compile(r"(\d+(?:\.\d+)*)\s+(\S.*)$")
ANNEX = re.compile(r"ANNEX ([A-Z])\b")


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


def parse(text):
    raise NotImplementedError("stage 1")

"""Reading the archive."""
import mailbox
from email.header import decode_header, make_header
from typing import Any, NamedTuple


class Mail(NamedTuple):
    name: str
    address: str
    sent: Any
    subject: str
    text: str
    raw: Any


def header(message, name):
    """A header as readable text on one line."""
    value = message.get(name, "")
    try:
        value = str(make_header(decode_header(value)))
    except (LookupError, UnicodeError):
        value = str(value)
    return " ".join(value.split())


def load(path):
    box = mailbox.mbox(path, create=False)
    try:
        return [header(m, "Subject") for m in box]
    finally:
        box.close()

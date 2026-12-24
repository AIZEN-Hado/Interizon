"""Reading the archive."""
import mailbox
from datetime import timezone
from email.header import decode_header, make_header
from email.utils import parseaddr, parsedate_to_datetime
from html.parser import HTMLParser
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


class Stripper(HTMLParser):
    """Collects the text of an HTML mail."""

    HIDDEN = ("script", "style", "title")
    BLOCKS = ("p", "div", "br", "li", "tr", "h1", "h2", "h3")

    def __init__(self):
        super().__init__()
        self.out, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        self.hidden += tag in self.HIDDEN
        if tag in self.BLOCKS:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.HIDDEN and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.out.append(data)


def strip_html(text):
    s = Stripper()
    s.feed(text)
    s.close()
    lines = (" ".join(x.split()) for x in "".join(s.out).splitlines())
    return "\n".join(x for x in lines if x)


def part_text(part):
    data = part.get_payload(decode=True) or b""
    try:
        return data.decode(part.get_content_charset() or "utf-8", "replace")
    except LookupError:
        return data.decode("latin-1")


def text_of(message):
    """The plain text, or the text of the HTML if there is no plain part."""
    parts = [p for p in message.walk() if not p.is_multipart() and p.get_filename() is None]
    for p in parts:
        if p.get_content_type() == "text/plain":
            return part_text(p)
    for p in parts:
        if p.get_content_type() == "text/html":
            return strip_html(part_text(p))
    return ""


def sent_at(message):
    try:
        when = parsedate_to_datetime(message.get("Date", ""))
    except (TypeError, ValueError):
        return None
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def load(path):
    box = mailbox.mbox(path, create=False)
    try:
        mails = []
        for m in box:
            name, address = parseaddr(header(m, "From"))
            mails.append(Mail(name, address, sent_at(m), header(m, "Subject"), text_of(m), m))
        return mails
    finally:
        box.close()

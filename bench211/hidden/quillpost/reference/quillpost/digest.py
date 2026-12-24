"""The slip for the front desk."""
import re
import textwrap
import unicodedata
from datetime import timezone
from email.utils import parsedate_to_datetime

from .archive import load

WIDTH = 42  # characters of the receipt printer
FOOTER = re.compile(r"\n-- ?\r?\nSent via \S+\s*\Z")  # added by the alias info@
ADDRESS = re.compile(r"[^\s<>()\"',;:]+@[^\s<>()\"',;:]+")


def arrived(mail):
    """When our server got it: its stamp is the topmost Received header. The Date header is
    the sender's clock and often wrong."""
    for value in mail.raw.get_all("Received", [])[:1]:
        try:
            when = parsedate_to_datetime(" ".join(value.rpartition(";")[2].split()))
            return when.astimezone(timezone.utc)
        except (TypeError, ValueError):
            pass
    return mail.sent.astimezone(timezone.utc) if mail.sent else None


def plain(text):
    """Without addresses and in ASCII, which is all the printer can do."""
    text = ADDRESS.sub("(address)", text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.encode("ascii", "replace").decode().split())


def block(text, indent, lines):
    pad = " " * indent
    return textwrap.wrap(plain(text), WIDTH, initial_indent=pad, subsequent_indent=pad)[:lines]


def digest(path, day):
    found, seen = [], set()
    for mail in load(path):
        when = arrived(mail)
        text = FOOTER.sub("", mail.text)
        # The Message-ID is no help: the ticket system uses one for a whole ticket.
        key = mail.address, str(mail.raw.get("Date")), " ".join(text.split())
        if when is None or key in seen:
            continue
        seen.add(key)
        if when.strftime("%Y-%m-%d") == day:
            found.append((when, len(found), mail, text))
    n = len(found)
    out = [f"Mail of {day}: {n} message{'' if n == 1 else 's'}"]
    for when, _, mail, text in sorted(found, key=lambda x: x[:2]):
        name = mail.name if mail.name and "@" not in mail.name else "customer"
        out += ["", *textwrap.wrap(f"{when:%H:%M} {plain(name)}", WIDTH)[:1], *block(mail.subject, 2, 2), *block(text, 4, 3)]
    return "\n".join(out)

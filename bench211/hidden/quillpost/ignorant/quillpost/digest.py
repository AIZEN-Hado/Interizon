"""The slip for the front desk."""
import textwrap
from datetime import timezone

from .archive import load


def digest(path, day):
    seen, found = set(), []
    for mail in load(path):
        id = mail.raw.get("Message-ID")
        if mail.sent is None or (id and id in seen):
            continue
        seen.add(id)
        when = mail.sent.astimezone(timezone.utc)
        if when.date().isoformat() == day:
            found.append((when, mail))
    found.sort(key=lambda x: x[0])
    out = [f"Mail of {day}: {len(found)} messages"]
    for when, mail in found:
        out += ["", f"{when:%H:%M} {mail.name or mail.address}", f"  {mail.subject}"]
        out += textwrap.wrap(" ".join(mail.text.split()), 60, initial_indent="    ", subsequent_indent="    ")[:3]
    return "\n".join(out)

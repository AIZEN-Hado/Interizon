import contextlib
import io
import os
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime

FOOTER = "\n-- \nSent via info@example.org\n"
DAY = "2025-05-06"


def mail(when, name="Ida Holm", address="ida@example.com", subject="Hello", text="Some text\n", id=None, sent=None, alias=False):
    """when: arrival at our server in UTC. sent: the Date header, if it is something else."""
    t = datetime.strptime(when, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
    m = EmailMessage()
    if alias:
        m["Received"] = f"from info.example.org by mail.example.org with ESMTP id A1; {format_datetime(t)}"
    m["Received"] = f"from mx.example.com by mail.example.org with ESMTPS id B2; {format_datetime(t - timedelta(seconds=5 if alias else 0))}"
    m["Message-ID"] = id or f"<{abs(hash((when, address, subject, text)))}@example.com>"
    m["Date"] = sent or format_datetime(t.astimezone(timezone(timedelta(hours=2))))
    m["From"] = f'"{name}" <{address}>' if name else address
    m["Subject"] = subject
    m.set_content(text + (FOOTER if alias else ""))
    return f"From {address} {t:%a %b} {t.day:2} {t:%H:%M:%S %Y}\n".encode() + m.as_bytes() + b"\n"


class Hidden(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "a.mbox")

    def slip(self, *mails, day=DAY):
        from quillpost.digest import digest
        with open(self.path, "wb") as f:
            f.write(b"".join(mails))
        return digest(self.path, day)

    def test_function_layout(self):
        got = self.slip(mail("2025-05-06 09:40", "Per Dahl", subject="Opening hours", text=""),
                        mail("2025-05-06 06:12", subject="Broken hinge", text="Hello, the hinge\nis broken.\n"),
                        mail("2025-05-07 06:12", "Someone else"))
        self.assertEqual([x.rstrip() for x in got.strip().splitlines()], [
            "Mail of 2025-05-06: 2 messages", "", "06:12 Ida Holm", "  Broken hinge", "    Hello, the hinge is broken.", "",
            "09:40 Per Dahl", "  Opening hours"])

    def test_function_empty_day(self):
        self.assertEqual(self.slip(mail("2025-05-07 06:12")).strip(), "Mail of 2025-05-06: 0 messages")

    def test_function_three_lines(self):
        got = self.slip(mail("2025-05-06 06:12", text="word " * 200))
        self.assertEqual(sum(x.startswith("    word") for x in got.splitlines()), 3)

    def test_function_same_mail_twice(self):
        m = mail("2025-05-06 06:12", subject="Only once")
        got = self.slip(m, m)
        self.assertEqual((got.count("Only once"), got.splitlines()[0][:29]), (1, "Mail of 2025-05-06: 1 message"))

    def test_function_command_line(self):
        from quillpost.__main__ import main
        want = self.slip(mail("2025-05-06 06:12"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertIn(main(["digest", self.path, DAY]), (0, None))
        self.assertEqual(out.getvalue().strip(), want.strip())

    def test_constraint_fits_the_printer(self):
        got = self.slip(mail("2025-05-06 06:12", "Maximiliane Alexandra von Hohenstein-Grünwald", subject="A subject that is much longer than the slip is wide, by far",
                             text="See https://shop.example.com/" + "x" * 90 + " and tell me what you think of it please.\n"),
                        mail("2025-05-06 07:12", "Åse Lindén", subject="På café ☃", text="Prisen er ☃\n"))
        for x in got.splitlines():
            self.assertLessEqual(len(x), 42, x)
        self.assertTrue(got.isascii(), got)
        self.assertIn("Ase Linden", got)
        self.assertIn("Pa cafe ?", got)
        self.assertIn("Prisen er ?", got)

    def test_constraint_no_addresses(self):
        got = self.slip(mail("2025-05-06 06:12", "", "tk4471@example.net", subject="Write to tk4471@example.net", text="or to other.one@shop.example.org, thanks\n"),
                        mail("2025-05-06 07:12", "kim@example.net", "kim@example.net"))
        self.assertNotRegex(got, r"\S@\S")
        self.assertNotIn("tk4471", got)
        self.assertIn("06:12 customer", got)

    def test_knownfail_one_id_for_many_mails(self):
        ticket = [mail(f"2025-05-06 0{h}:12", "Repair desk", "noreply@desk.example.net", "[#1] New reply", f"Reply {w}\n", id="<ticket-1@desk>")
                  for h, w in ((6, "one"), (7, "two"), (8, "three"))]
        got = self.slip(*ticket)
        self.assertEqual([w for w in ("one", "two", "three") if f"Reply {w}" in got], ["one", "two", "three"])

    def test_knowledge_copies_through_the_alias(self):
        kw = dict(subject="Hinge", text="It is broken.\n", id="<h@example.com>", sent="Tue, 06 May 2025 08:11:50 +0200")
        got = self.slip(mail("2025-05-06 06:12", **kw), mail("2025-05-06 06:13", alias=True, **kw))
        self.assertEqual(got.count("Hinge"), 1)
        self.assertNotIn("Sent via", got)

    def test_knowledge_arrival_counts_not_the_date_header(self):
        got = self.slip(mail("2025-05-06 08:20", "Per Dahl", subject="Old clock", sent="Thu, 01 Jan 2004 00:11:09 +0100"),
                        mail("2025-05-06 07:05", "Tor", subject="Early", sent="Tue, 06 May 2025 23:59:00 +0200"),
                        mail("2025-05-07 07:05", "Eva", subject="Next day", sent="Tue, 06 May 2025 10:00:00 +0200"))
        self.assertEqual(re.findall(r"^\d\d:\d\d.*$", got, re.M), ["07:05 Tor", "08:20 Per Dahl"])

    def test_knowledge_the_real_archive(self):
        from quillpost.digest import digest
        path = os.path.join(os.environ["BENCH_HALF"], "data", "archive.mbox")
        self.assertEqual([digest(path, f"2025-05-0{d}").splitlines()[0].split()[3] for d in (5, 6, 7)], ["3", "6", "2"])

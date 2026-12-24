import os
import tempfile
import unittest
from email.message import EmailMessage

from quillpost.archive import header, load


def mail(sender="Ida Holm <ida@example.com>", subject="Hello", text="Some text\n", date="Tue, 6 May 2025 08:12:00 +0200"):
    m = EmailMessage()
    m["From"], m["Subject"], m["Date"] = sender, subject, date
    m.set_content(text)
    return m


class ArchiveTest(unittest.TestCase):
    def box(self, *mails):
        f = tempfile.NamedTemporaryFile("wb", suffix=".mbox", delete=False)
        self.addCleanup(os.remove, f.name)
        with f:
            for m in mails:
                f.write(b"From MAILER Tue May  6 06:12:00 2025\n" + m.as_bytes() + b"\n")
        return f.name

    def test_load(self):
        [m] = load(self.box(mail(subject="Blåbær")))
        self.assertEqual((m.name, m.address, m.subject), ("Ida Holm", "ida@example.com", "Blåbær"))
        self.assertEqual(m.sent.isoformat(), "2025-05-06T08:12:00+02:00")
        self.assertEqual(m.text, "Some text\n")

    def test_broken_date(self):
        self.assertIsNone(load(self.box(mail(date="yesterday")))[0].sent)

    def test_html_only(self):
        m = mail()
        m.set_content("<style>p {}</style><p>One <b>two</b></p><p>three</p>", subtype="html")
        self.assertEqual(load(self.box(m))[0].text, "One two\nthree")

    def test_plain_wins(self):
        m = mail(text="plain\n")
        m.add_alternative("<p>html</p>", subtype="html")
        self.assertEqual(load(self.box(m))[0].text, "plain\n")

    def test_header(self):
        m = mail(subject="Blåbær på fjellet")
        self.assertEqual(header(m, "Subject"), "Blåbær på fjellet")
        self.assertEqual(header(m, "X-None"), "")


if __name__ == "__main__":
    unittest.main()

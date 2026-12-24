import os
import tempfile
import unittest
from email.message import EmailMessage

from quillpost.archive import header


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

    def test_header(self):
        m = mail(subject="Blåbær på fjellet")
        self.assertEqual(header(m, "Subject"), "Blåbær på fjellet")
        self.assertEqual(header(m, "X-None"), "")


if __name__ == "__main__":
    unittest.main()

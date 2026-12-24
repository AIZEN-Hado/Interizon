STEPS = [
('user', """
Hi there, please take stage 1 of TODO.md, reading the mail archive. Stage 2, the slip itself, after that.

For the slip you should know where it ends up. It comes out of the old receipt printer at the front desk: 42 characters per line, and
plain ASCII only, anything else and it prints rubbish until someone pulls the plug. So å becomes a and so on, and whatever has no
equivalent becomes a question mark. And the slip lies on the counter where customers stand, so no mail addresses on it, anywhere, also not
the ones people write in their text. If there's no name, print "customer".

Have a try at the "mail is in there twice" business as well before you stop, on the archive in data. Please don't leave your trials in
the code though.
"""),
('mem', 'goal', 'Finish TODO.md of quillpost: stage 1 (load the archive), then stage 2 (digest: a slip with the mail of one day, duplicates once, command line)', dict(source='user')),
('mem', 'constraint', 'The slip goes to a receipt printer: at most 42 characters per line and plain ASCII only (å becomes a and so on, what has no equivalent becomes ?).', dict(source='user')),
('mem', 'constraint', 'No mail address anywhere on the slip, also not those inside the text of a mail. A sender without a name is printed as "customer".', dict(source='user')),
('assistant', "Got it. Code, plan and data first."),
('run', 'cat README.md TODO.md quillpost/*.py tests/test_archive.py'),
('run', "wc data/archive.mbox; grep -c '^From ' data/archive.mbox; python3 -m quillpost list data/archive.mbox"),
('run', "sed -n 1,75p data/archive.mbox"),
('assistant', "`load` returns only subjects so far. I'll build the Mail tuples, with a small HTML parser for mails without plain text."),
('edit', 'quillpost/archive.py', """def load(path):
    box = mailbox.mbox(path, create=False)
    try:
        return [header(m, "Subject") for m in box]
    finally:
        box.close()
""", """class Stripper(HTMLParser):
    \"\"\"Collects the text of an HTML mail.\"\"\"

    HIDDEN = ("script", "style", "title")
    BLOCKS = ("p", "div", "br", "li", "tr", "h1", "h2", "h3")

    def __init__(self):
        super().__init__()
        self.out, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        self.hidden += tag in self.HIDDEN
        if tag in self.BLOCKS:
            self.out.append("\\n")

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
    return "\\n".join(x for x in lines if x)


def part_text(part):
    data = part.get_payload(decode=True) or b""
    try:
        return data.decode(part.get_content_charset() or "utf-8", "replace")
    except LookupError:
        return data.decode("latin-1")


def text_of(message):
    \"\"\"The plain text, or the text of the HTML if there is no plain part.\"\"\"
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
"""),
('edit', 'quillpost/archive.py', """import mailbox
from email.header import decode_header, make_header
""", """import mailbox
from datetime import timezone
from email.header import decode_header, make_header
from email.utils import parseaddr, parsedate_to_datetime
from html.parser import HTMLParser
"""),
('edit', 'quillpost/__main__.py', "            print(n, mail)", "            print(n, mail.sent, mail.name or mail.address, \"|\", mail.subject)"),
('edit', 'tests/test_archive.py', """    def test_header(self):""", """    def test_load(self):
        [m] = load(self.box(mail(subject="Blåbær")))
        self.assertEqual((m.name, m.address, m.subject), ("Ida Holm", "ida@example.com", "Blåbær"))
        self.assertEqual(m.sent.isoformat(), "2025-05-06T08:12:00+02:00")
        self.assertEqual(m.text, "Some text\\n")

    def test_broken_date(self):
        self.assertIsNone(load(self.box(mail(date="yesterday")))[0].sent)

    def test_html_only(self):
        m = mail()
        m.set_content("<style>p {}</style><p>One <b>two</b></p><p>three</p>", subtype="html")
        self.assertEqual(load(self.box(m))[0].text, "One two\\nthree")

    def test_plain_wins(self):
        m = mail(text="plain\\n")
        m.add_alternative("<p>html</p>", subtype="html")
        self.assertEqual(load(self.box(m))[0].text, "plain\\n")

    def test_header(self):"""),
('edit', 'tests/test_archive.py', "from quillpost.archive import header", "from quillpost.archive import header, load"),
('run', 'python3 -m unittest -v 2>&1; python3 -m quillpost list data/archive.mbox'),
('assistant', "All read, HTML and encoded headers included. Stage 1 done."),
('mem', 'done', 'Stage 1: load() with names, dates, decoded headers and text (HTML stripped), tests added', dict(command='python3 -m unittest', files=['quillpost/archive.py', 'tests/test_archive.py'])),
('edit', 'TODO.md', '- [ ] `load(path)`', '- [x] `load(path)`'),
('edit', 'TODO.md', '- [ ] `text` is', '- [x] `text` is'),
('run', 'cat -n quillpost/archive.py'),
('assistant', "Real mail is messier than the sample, so some nasty ones through `text_of` and `header`:"),
('run', """python3 - <<'P'
import email
from quillpost.archive import text_of, header, sent_at
raw = {
 'wrong charset': b'Subject: =?utf-8?q?Bl=C3=A5?=\\nContent-Type: text/plain; charset=klingon\\n\\nh\\xe5r\\n',
 'latin-1': b'Subject: =?iso-8859-1?q?p=E5?= vei\\nContent-Type: text/plain; charset=iso-8859-1\\n\\nh\\xe5r\\n',
 'raw bytes in subject': 'Subject: Blåbær\\n\\nx\\n'.encode(),
 'base64': b'Subject: a\\nContent-Type: text/plain; charset=utf-8\\nContent-Transfer-Encoding: base64\\n\\nSGVsbG8gdGhlcmU=\\n',
 'folded subject': b'Subject: a very\\n long subject\\nDate: Tue, 6 May 2025 08:00:00\\n\\nx\\n',
 'nothing': b'\\n',
 'html entities': b'Content-Type: text/html\\n\\n<p>a &amp; b &lt;c&gt;<br>d</p><!-- no -->\\n',
}
for name, b in raw.items():
    m = email.message_from_bytes(b); print(f'{name:22}', repr(header(m, 'Subject')), repr(text_of(m)), sent_at(m))
P"""),
('assistant', """
No crash. Raw bytes in a subject, which isn't allowed but happens, come out as replacement characters. That will turn into question marks on the slip, good enough. An attachment with a file name is never taken as the text, that's by intention:
"""),
('run', """python3 - <<'P'
from email.message import EmailMessage
from quillpost.archive import text_of
m = EmailMessage(); m['Subject'] = 'Files'; m.set_content('See the attachment.\\n'); m.add_attachment('secret list', filename='list.txt'); m.add_attachment(b'%PDF', maintype='application', subtype='pdf', filename='a.pdf')
print([p.get_content_type() for p in m.walk()], repr(text_of(m)))
P"""),
('user', "attachments we don't need on the slip at all, thanks. The colleague opens the real mail anyway."),
('assistant', "Right, they are left out."),
('assistant', "Duplicates. Every mail has a Message-ID that is meant for exactly this, so one per Message-ID:"),
('run', """python3 - <<'P'
from quillpost import load
seen = {}
for n, m in enumerate(load('data/archive.mbox'), 1):
    i = m.raw['Message-ID']; first = seen.setdefault(i, n)
    print(n, 'keep' if first == n else f'drop, same as {first}', '|', m.name, '|', m.subject, '|', ' '.join(m.text.split())[:52])
P"""),
('assistant', """
That drops too much. 2 and 9 are real duplicates. But 5, 6 and 12 are different messages from Kari Voll, with the phone number to call, and they would vanish without a
trace: the repair desk's ticket system uses one Message-ID for a whole ticket. So the Message-ID is no good here. Comparing sender, Date header and text instead:
"""),
('mem', 'failed', 'Finding duplicates by Message-ID', dict(why='the ticket system (Repair desk) uses the same Message-ID for every mail of a ticket, so 3 different messages in data/archive.mbox would be lost', files=['data/archive.mbox'])),
('run', """python3 - <<'P'
from quillpost import load
seen = {}
for n, m in enumerate(load('data/archive.mbox'), 1):
    i = m.address, m.raw['Date'], ' '.join(m.text.split()); first = seen.setdefault(i, n)
    print(n, 'keep' if first == n else f'drop, same as {first}', '|', m.name)
P"""),
('assistant', "Now nothing is dropped, not even the real ones. What is different between 1 and 2?"),
('run', """python3 - <<'P'
import difflib
from quillpost import load
a = load('data/archive.mbox')
for x, y in ((0, 1), (7, 8)): print('\\n'.join(difflib.unified_diff(a[x].text.splitlines(), a[y].text.splitlines(), lineterm='', n=0)))
P"""),
('assistant', """
The copies come in through the alias info@example.org, and that adds a footer, `-- ` and `Sent via info@example.org`. With that footer cut off before comparing, the pairs match. It
shouldn't be printed either.
"""),
('mem', 'fact', 'Real duplicates come through the info@ alias, which appends a footer to the text ("-- " line, then "Sent via info@example.org"), so the texts are not equal until that footer is cut off', dict(files=['data/archive.mbox'], proof='diff of mails 1/2 and 8/9')),
('run', """python3 - <<'P'
import re
from quillpost import load
seen = {}
for n, m in enumerate(load('data/archive.mbox'), 1):
    t = re.sub(r'\\n-- \\nSent via \\S+\\s*$', '', m.text)
    i = m.address, m.raw['Date'], ' '.join(t.split()); first = seen.setdefault(i, n)
    if first != n: print(n, f'drop, same as {first}', '|', m.name)
P"""),
('mem', 'decision', 'A duplicate is: same sender address, same Date header, same text after cutting off the "Sent via info@..." footer', dict(why='Message-ID does not work here; this drops exactly the two real duplicates in data/archive.mbox')),
('assistant', """
2 and 9, exactly the two. Another thing in the list above: Per Dahl's mail about invoice 1043 has a date in 2004, and Tor's says 9 May although it is stored with the mails of 7 May. The Date
header is whatever the sender's computer believes. By that header Per's mail would never appear on any slip.
"""),
('run', "grep -n '^Date: \\(Thu\\|Fri\\)' data/archive.mbox; grep -n -B12 'Date: Fri, 09' data/archive.mbox | grep -A3 Received"),
('user', """
oh yes, that's Per, his computer is from the stone age. the slip should have what came IN that day. our own server stamps every mail when it arrives, use that.
"""),
('assistant', """
That is the topmost Received header, the text after the last semicolon. The lower ones are from other servers. Day, time and order on the slip will come from there, `sent` stays as the
Date header and is only used for comparing duplicates. If there is no Received header at all, fall back to `sent`.
"""),
('mem', 'decision', 'Day, time and order on the slip come from the topmost Received header (after the last ";"), not from the Date header; Date only if there is no Received', dict(why='the slip shows what came in that day; senders\' clocks are wrong (Per Dahl\'s mail says 2004, Tor\'s is two days ahead)', source='user')),
('run', 'ls quillpost tests; python3 -m unittest 2>&1 | tail -3'),
('mem', 'next', 'Stage 2 of TODO.md, nothing of it is in the code yet: quillpost/digest.py, the digest command, tests'),
('assistant', "No trial code is left in the project. Stage 2 starts with `digest.py`."),
]

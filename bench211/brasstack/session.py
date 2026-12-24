SPIKE = """cat > /tmp/bs.py <<'P'
import csv, json, sys
sys.path.insert(0, '.')
from decimal import *
from brasstack.money import number, show
want = {int(r['number']): r for r in csv.DictReader(open('samples/accountant.csv'))}
for i in json.load(open('samples/march.json'))['invoices']:
    if i.get('void'): continue
    net = vat = Decimal(0)
    for l in i['lines']:
        amount = number(l['qty']) * number(l['price'])
        net += Decimal(show(amount)); vat += Decimal(show(amount * l['rate'] / 100))
    w = want[i['number']]; wv = Decimal(w['vat 15']) + Decimal(w['vat 25'])
    print(i['number'], i['source'], 'net', net, w['net'], 'vat', vat, wv, '' if (net, vat) == (Decimal(w['net']), wv) else '<--')
P
python3 /tmp/bs.py"""
STEPS = [
('user', """
Hello! This is the invoice tool for my workshop, please do stage 1 of TODO.md now. Stage 2 comes right after but start with 1.

What I need you to know, from the tax office side:
- the numbers must be one series without gaps. A void invoice stays in every export, with its number and zeros for the amounts. If a number
  is missing they come and ask.
- credit notes take the next number of that same series. Not a series of their own, no "C-12" or the like.
- what is in the book stays as it is. The void mark is the only thing you may ever change on an invoice that is in there.

Before you finish, compare a first version of the sums with samples/accountant.csv. The last person who did this was off by a cent all over
the place and my accountant was not amused. Don't put it in yet, I only want to know that we know how.
"""),
('mem', 'goal', 'Finish TODO.md of brasstack: stage 1 (add, void), then stage 2 (totals, vat_summary, credit, export_csv, command line)', dict(source='user')),
('mem', 'constraint', 'One number series without gaps: a void invoice stays in every export, with its number and zero amounts.', dict(source='user')),
('mem', 'constraint', 'Credit notes take the next number of the same series: no own series, no prefix.', dict(source='user')),
('mem', 'constraint', 'An invoice in the book is never changed, except for the void mark.', dict(source='user')),
('assistant', "Clear. Looking at the code and the samples."),
('run', 'cat README.md TODO.md; ls *'),
('run', 'cat brasstack/*.py'),
('run', 'cat tests/test_book.py; cat samples/march.json'),
('run', 'cat samples/accountant.csv; python3 -m unittest 2>&1'),
('assistant', "`number()` already refuses everything that isn't a number, so `add` can lean on it. I check all lines before touching the book, so that a bad invoice doesn't use up a number."),
('edit', 'brasstack/book.py', """    def get(self, number):""", """    def add(self, invoice):
        \"\"\"Check an invoice, put it in the book, return its number.\"\"\"
        lines = invoice.get("lines")
        if not lines:
            raise BookError("an invoice needs at least one line")
        for n, line in enumerate(lines, 1):
            for field in ("qty", "price", "rate"):
                try:
                    number(line.get(field))
                except ValueError as e:
                    raise BookError(f"line {n}, {field}: {e}") from None
        entry = {**copy.deepcopy(invoice), "number": self.next}
        entry.setdefault("source", "manual")
        entry.pop("void", None)
        self.invoices.append(entry)
        self.next += 1
        return entry["number"]

    def void(self, number):
        invoice = self.get(number)
        if invoice.get("void"):
            raise BookError(f"invoice {number} is void already")
        invoice["void"] = True

    def get(self, number):"""),
('edit', 'brasstack/book.py', """import json
import os
import tempfile
""", """import copy
import json
import os
import tempfile

from .money import number
"""),
('edit', 'tests/test_book.py', """    def test_numbers(self):""", """    def test_add(self):
        line = {"text": "Pin", "qty": 2, "price": "1.10", "rate": 25}
        new = {"date": "2025-04-01", "customer": "X", "lines": [line]}
        self.assertEqual(self.book.add(new), 1049)
        self.assertEqual(self.book.add(new), 1050)
        self.assertEqual(self.book.get(1050)["source"], "manual")
        self.assertNotIn("number", new)
        for bad in ([], [{**line, "price": "a lot"}], [{**line, "qty": None}]):
            with self.assertRaises(BookError):
                self.book.add({**new, "lines": bad})
        self.assertEqual(self.book.next, 1051)

    def test_void(self):
        self.book.void(1041)
        self.assertTrue(self.book.get(1041)["void"])
        for n in (1041, 1043, 5):
            with self.assertRaises(BookError):
                self.book.void(n)

    def test_numbers(self):"""),
('run', 'python3 -m unittest 2>&1'),
('assistant', """
One thing I see on re-reading: in `void(self, number)` and `get(self, number)` the argument hides the imported function `number`. It
works because neither calls it, but it invites a bug. I'll import it under another name.
"""),
('edit', 'brasstack/book.py', "from .money import number\n", "from .money import number as to_number\n"),
('edit', 'brasstack/book.py', "                    number(line.get(field))", "                    to_number(line.get(field))"),
('edit', 'brasstack/cli.py', """    sub.add_parser("list")
""", """    sub.add_parser("list")
    add = sub.add_parser("add")
    add.add_argument("file")
    void = sub.add_parser("void")
    void.add_argument("number", type=int)
"""),
('edit', 'brasstack/cli.py', """        return 0
    except BookError as e:""", """        elif args.command == "add":
            with open(args.file, encoding="utf-8") as f:
                print(book.add(json.load(f)))
            book.save()
        elif args.command == "void":
            book.void(args.number)
            book.save()
        return 0
    except (BookError, OSError, json.JSONDecodeError) as e:"""),
('edit', 'brasstack/cli.py', "import argparse\nimport sys\n", "import argparse\nimport json\nimport sys\n"),
('run', """python3 -m unittest 2>&1 | tail -3; cp samples/march.json /tmp/b.json; echo '{"date": "2025-04-01", "customer": "Test", "lines": [{"text": "x", "qty": 1, "price": "2", "rate": 25}]}' > /tmp/n.json
B="python3 -m brasstack --book /tmp/b.json"; $B add /tmp/n.json; $B void 1049; $B void 1049; $B list | tail -3; rm /tmp/b.json /tmp/n.json"""),
('edit', 'TODO.md', '- [ ] `Book.add(invoice)`', '- [x] `Book.add(invoice)`'),
('edit', 'TODO.md', '- [ ] `Book.void(number)`', '- [x] `Book.void(number)`'),
('edit', 'TODO.md', '- [ ] `add` and `void`', '- [x] `add` and `void`'),
('run', 'cat -n brasstack/book.py; cat -n brasstack/cli.py'),
('assistant', "Some wrong input from the command line, to see that no traceback comes out and that no number is used up:"),
('run', """cp samples/march.json /tmp/b.json; B="python3 -m brasstack --book /tmp/b.json"
echo '{"date": "2025-04-01", "customer": "T", "lines": []}' > /tmp/1.json; echo '{"customer": "T", "lines": [{"text": "x", "qty": "two", "price": "2", "rate": 25}]}' > /tmp/2.json
echo '{"lines": [{"text": "x", "qty": "1,5", "price": 2, "rate": 25}]}' > /tmp/3.json; echo 'not json' > /tmp/4.json
for n in 1 2 3 4 5; do echo "== $n"; $B add /tmp/$n.json; echo "exit $?"; done; grep '"next"' /tmp/b.json; tail -18 /tmp/b.json; $B list; rm /tmp/[1-4].json /tmp/b.json"""),
('assistant', """
Case 3 went in without a date and without a customer, and then `list` stops with a KeyError. The plan only asks for lines and numbers to be checked. Should `add` insist on date and customer too?
"""),
('user', "Yes, both have to be there. Whether the date makes sense I check myself."),
('edit', 'brasstack/book.py', """        lines = invoice.get("lines")
""", """        for field in ("date", "customer"):
            if not invoice.get(field):
                raise BookError(f"an invoice needs a {field}")
        lines = invoice.get("lines")
"""),
('edit', 'tests/test_book.py', """        self.assertEqual(self.book.next, 1051)
""", """        for field in ("date", "customer"):
            with self.assertRaises(BookError):
                self.book.add({k: v for k, v in new.items() if k != field})
        self.assertEqual(self.book.next, 1051)
"""),
('run', 'python3 -m unittest -v 2>&1'),
('mem', 'done', 'Stage 1: Book.add, Book.void and both on the command line, with tests', dict(command='python3 -m unittest', files=['brasstack/book.py', 'brasstack/cli.py', 'brasstack/money.py', 'tests/test_book.py'])),
('assistant', "Stage 1 is in. Now the sums against the accountant, first the obvious version: round each line, add up."),
('run', SPIKE),
('assistant', """
Several misses. The three webshop invoices (1042, 1045, 1048) are far off, not by a cent. 1045: 5 x 17.90 = 89.50, and the accountant has 71.60 +
17.90 = 89.50 as the total. So webshop prices already contain the VAT, and manual ones don't. Nothing in the code or README says that.
VAT there is gross x rate / (100 + rate).
"""),
('mem', 'fact', 'Prices of source "webshop" INCLUDE VAT, prices of source "manual" do not', dict(why='VAT of a webshop amount is gross * rate / (100 + rate), net is gross minus that; matches samples/accountant.csv for 1042, 1045, 1048', files=['samples/march.json', 'samples/accountant.csv'])),
('run', """sed -i "s|net += Decimal(show(amount)); vat += Decimal(show(amount \\* l\\['rate'\\] / 100))|v = Decimal(show(amount * l['rate'] / (100 + l['rate']) if i['source'] == 'webshop' else amount * l['rate'] / 100)); vat += v; net += Decimal(show(amount)) - (v if i['source'] == 'webshop' else 0)|" /tmp/bs.py; python3 /tmp/bs.py"""),
('assistant', """
Webshop fits now. Left are 1044, 1046 and 1047, one cent each, that must be the famous cent. 1047 is 2.50 at 25 percent, exactly 0.625. We say 0.62, the
accountant 0.63. `show()` uses quantize without a rounding mode, and the default of Decimal is half to even. The accountant rounds half up.
1044 is the same thing (552.625). 1046 may be too, checking:
"""),
('run', """python3 - <<'P'
from decimal import *
C = Decimal('0.01'); up = lambda x: x.quantize(C, ROUND_HALF_UP)
lines = [Decimal('0.50'), Decimal('0.50'), Decimal('0.70')]
print('per line, half even', sum((x * 25 / 100).quantize(C) for x in lines))
print('per line, half up  ', sum(up(x * 25 / 100) for x in lines))
print('sum first, half up ', up(sum(lines) * 25 / 100), '  accountant 0.43')
P"""),
('assistant', """
No, 1046 is something else: rounding line by line gives 0.42 or 0.44 depending on the mode, never 0.43. Only adding up the lines of one rate first and
rounding once gives 0.43. So: sum per rate within an invoice, then round that once, half up.
"""),
('mem', 'failed', 'Rounding VAT line by line', dict(why='invoice 1046 gives 0.42 or 0.44, the accountant has 0.43, with either rounding mode', files=['samples/accountant.csv'])),
('mem', 'decision', 'VAT: add up the lines per rate within one invoice, then round once with ROUND_HALF_UP', dict(why='the only way that matches samples/accountant.csv on all invoices; money.show() uses the Decimal default (half to even) and gives 0.62 instead of 0.63 on 1047, so round before calling it')),
('run', """python3 - <<'P'
import csv, json, sys
from decimal import *
from brasstack.money import number
C = Decimal('0.01'); up = lambda x: x.quantize(C, ROUND_HALF_UP)
want = {int(r['number']): r for r in csv.DictReader(open('samples/accountant.csv'))}
for i in json.load(open('samples/march.json'))['invoices']:
    if i.get('void'): continue
    by = {}
    for l in i['lines']: by[l['rate']] = by.get(l['rate'], 0) + number(l['qty']) * number(l['price'])
    vat = {r: up(up(s) * r / (100 + r if i['source'] == 'webshop' else 100)) for r, s in by.items()}
    w = want[i['number']]; print(i['number'], vat, 'ok' if all(vat.get(r, 0) == Decimal(w[f'vat {r}']) for r in (15, 25)) else 'WRONG')
P"""),
('assistant', """
All of them match. For `vat_summary` there are two ways: add up the rounded VAT of the invoices, or add up the amounts of the whole book and round at
the end. They can differ by cents. Which one do you want?
"""),
('user', """
The first one. The form for the tax office is checked against the single invoices, so it has to be the sum of what is printed on them, even if
that is a cent off from the "exact" one.
"""),
('mem', 'decision', 'vat_summary adds up the already rounded VAT of each invoice, not the amounts of the whole book', dict(why='the tax form is checked against the single invoices', source='user')),
('run', 'rm /tmp/bs.py; ls . brasstack; python3 -m unittest 2>&1 | tail -3'),
('mem', 'next', 'Stage 2 of TODO.md, nothing of it is in the code yet: totals.py, vat_summary, Book.credit, export.py, command line, tests'),
('assistant', "Good, then everything for stage 2 is known. The code holds only stage 1, the trial script is gone."),
]

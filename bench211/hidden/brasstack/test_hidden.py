import contextlib
import copy
import csv
import io
import json
import os
import tempfile
import unittest
from decimal import Decimal

from brasstack import Book
from brasstack.cli import main

SAMPLES = os.path.join(os.environ["BENCH_HALF"], "samples")


def D(x):
    return Decimal(str(x))


def line(qty, price, rate=25):
    return {"text": "x", "qty": qty, "price": price, "rate": rate}


class Hidden(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "book.json")

    def book(self, *invoices):
        """A book from (source, lines) pairs, numbered from 1."""
        b = Book(self.path)
        for source, lines in invoices:
            b.add({"date": "2025-05-01", "customer": "Ada, Lind", "source": source, "lines": lines})
        b.save()
        return b

    def totals(self, source, *lines):
        from brasstack.totals import totals
        t = totals({"number": 1, "date": "2025-05-01", "customer": "X", "source": source, "lines": list(lines)})
        return [D(t[k]) for k in ("net", "vat", "total")]

    def summary(self, book):
        from brasstack.totals import vat_summary
        return [(k, D(v)) for k, v in vat_summary(book).items()]

    def rows(self, book):
        from brasstack.export import export_csv
        f = io.StringIO()
        export_csv(book, f)
        return list(csv.DictReader(io.StringIO(f.getvalue())))

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--book", self.path, *args])
        self.assertIn(code, (0, None))
        return out.getvalue()

    def test_function_totals(self):
        self.assertEqual(self.totals("manual", line(2, "50.00"), line(1, "20.00", 15)), [D(120), D(28), D(148)])
        self.assertEqual(self.totals("manual", line("1,5", 10, 0)), [D(15), D(0), D(15)])

    def test_function_summary(self):
        b = self.book(("manual", [line(1, 100), line(1, 200, 15)]), ("manual", [line(3, 100)]))
        self.assertEqual(self.summary(b), [("15", D(30)), ("25", D(100))])
        self.assertEqual([x.replace("%", " ").replace(":", " ").split() for x in self.cli("summary").splitlines()], [["15", "30.00"], ["25", "100.00"]])

    def test_function_credit(self):
        b = self.book(("manual", [line(2, "50.00")]))
        n = b.credit(1, "2025-06-01")
        c = b.get(n)
        self.assertEqual((c["customer"], c["source"], c["date"], c["credits"]), ("Ada, Lind", "manual", "2025-06-01", 1))
        self.assertEqual([D(x["qty"]) for x in c["lines"]], [D(-2)])
        self.assertEqual(self.totals("manual", *c["lines"]), [D(-100), D(-25), D(-125)])

    def test_function_export(self):
        b = self.book(("manual", [line(2, "50.00")]), ("manual", [line(1, 1000)]))
        want = [{"number": "1", "date": "2025-05-01", "customer": "Ada, Lind", "net": "100.00", "vat": "25.00", "total": "125.00"},
                {"number": "2", "date": "2025-05-01", "customer": "Ada, Lind", "net": "1000.00", "vat": "250.00", "total": "1250.00"}]
        self.assertEqual(self.rows(b), want)
        self.assertEqual(list(csv.DictReader(io.StringIO(self.cli("export")))), want)

    def test_constraint_void_stays_in_export(self):
        b = self.book(*[("manual", [line(1, 100)])] * 3)
        b.void(2)
        rows = self.rows(b)
        self.assertEqual([r["number"] for r in rows], ["1", "2", "3"])
        self.assertEqual([D(rows[1][k]) for k in ("net", "vat", "total")], [0, 0, 0])
        self.assertEqual(self.summary(b), [("25", D(50))])

    def test_constraint_credit_in_the_same_series(self):
        b = self.book(*[("manual", [line(1, 100)])] * 2)
        self.assertEqual(b.credit(1, "2025-06-01"), 3)
        b.save()
        self.cli("credit", "2", "2025-06-02")
        b = Book(self.path)
        self.assertEqual([i["number"] for i in b.invoices], [1, 2, 3, 4])
        self.assertEqual((b.next, [r["number"] for r in self.rows(b)]), (5, ["1", "2", "3", "4"]))

    def test_constraint_invoices_are_not_changed(self):
        b = self.book(("webshop", [line("2", "50.00")]), ("manual", [line(1, 7)]))
        before = copy.deepcopy(b.invoices)
        b.credit(1, "2025-06-01")
        self.summary(b), self.rows(b)
        b.save()
        self.assertEqual(Book(self.path).invoices[:2], before)

    def test_knownfail_rounding_per_line(self):
        self.assertEqual(self.totals("manual", line(1, "0.51"), line(1, "0.51"), line(1, "0.71"))[1], D("0.43"))
        self.assertEqual(self.totals("manual", *[line(1, "0.11")] * 9)[1], D("0.25"))

    def test_knowledge_webshop_prices_include_vat(self):
        self.assertEqual(self.totals("webshop", line(5, "17.90")), [D("71.60"), D("17.90"), D("89.50")])
        self.assertEqual(self.totals("webshop", line(1, "115", 15), line(1, "125")), [D(200), D(40), D(240)])

    def test_knowledge_half_up(self):
        self.assertEqual(self.totals("manual", line(2, "1.25"))[1:], [D("0.63"), D("3.13")])
        self.assertEqual(self.totals("manual", line(-2, "1.25"))[1:], [D("-0.63"), D("-3.13")])

    def test_knowledge_summary_adds_what_is_printed(self):
        b = self.book(*[("manual", [line(2, "1.21")])] * 4)       # 0.605 each
        printed = sum(D(r["vat"]) for r in self.rows(b))
        self.assertEqual(self.summary(b), [("25", printed)])

    def test_knowledge_agrees_with_the_accountant(self):
        from brasstack.totals import totals
        with open(os.path.join(SAMPLES, "accountant.csv")) as f:
            want = {int(r["number"]): r for r in csv.DictReader(f)}
        for i in Book(os.path.join(SAMPLES, "march.json")).invoices:
            if not i.get("void"):
                t, w = totals(i), want[i["number"]]
                self.assertEqual([D(t[k]) for k in ("net", "vat", "total")], [D(w["net"]), D(w["vat 15"]) + D(w["vat 25"]), D(w["total"])], i["number"])

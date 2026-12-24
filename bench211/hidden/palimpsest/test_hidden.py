import contextlib
import io
import os
import tempfile
import unittest
from datetime import date, timedelta

from palimpsest import Clause
from palimpsest.__main__ import main

LONG = "The Supplier keeps a stock of spare parts at the site, checks it at each visit and replaces what was used."


def c(number, text, *marks, annex=""):
    return Clause(annex, number, text, tuple(marks))


def load(path):
    from palimpsest import parse
    with open(path, encoding="utf-8") as f:
        return parse(f.read())


class Hidden(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = d.name

    def file(self, name, data):
        path = os.path.join(self.dir, name)
        with open(path, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode())
        return path

    def kinds(self, old, new):
        from palimpsest.compare import compare
        return [(x.kind, (x.new or x.old).label) for x in compare(old, new)]

    def report(self, old, new):
        from palimpsest.compare import compare, report
        return report(compare(old, new))

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main(["compare", *args])
            except SystemExit as e:
                code = e.code
        return code or 0, out.getvalue()

    def test_function_kinds(self):
        old = [c("1", LONG, "#k1"), c("2", "Either side can end this at the end of a year.", "#k2"), c("3", "Travel is free.", "#k3"), c("4", "Same.", "#k4")]
        new = [c("1", LONG.replace("spare parts", "all spare parts"), "#k1"), c("2", "Quite different words, nothing of which was there.", "#k2"),
               c("4", "Same.", "#k4"), c("5", "A new one.", "#k5")]
        self.assertEqual(self.kinds(old, new), [("edited", "1"), ("rewritten", "2"), ("added", "5"), ("removed", "3")])
        self.assertEqual(self.kinds(old, old), [])

    def test_function_sides(self):
        from palimpsest.compare import compare
        a, b = c("1", "Old text here.", "#k1"), c("9", "New text there.", "#k9")
        self.assertEqual([(x.kind, x.old, x.new) for x in compare([a], [b])], [("added", None, b), ("removed", a, None)])

    def test_function_report(self):
        got = self.report([c("3.1", "The fee is 10 euros a year.", "#k1", annex="A"), c("2", "Gone.", "#k2")], [c("3.1", "The fee is 12 euros a year.", "#k1", annex="A")])
        lines = [x.strip() for x in got.splitlines() if x.strip()]
        self.assertEqual(lines, ["edited A/3.1", "- The fee is 10 euros a year.", "+ The fee is 12 euros a year.", "removed 2", "- Gone."])

    def test_function_command_line(self):
        a, b = self.file("a", "1 One and two. {#k1}\n"), self.file("b", "1 One and two and three. {#k1}\n")
        code, out = self.cli(a, b)
        self.assertIn("edited 1", out)
        self.assertIn("+ One and two and three.", out)

    def test_constraint_confidential_text_is_not_shown(self):
        old = [c("1", "The price is 1111 euros a year.", "C", "#k1"), c("2", "Bonus of 2222 euros.", "C", "#k2"), c("3", "Discount of 3333 euros, open now.", "C", "#k3")]
        new = [c("1", "The price is 4444 euros a year.", "C", "#k1"), c("3", "Discount of 5555 euros, open now.", "#k3"), c("4", "Penalty of 6666 euros.", "C", "#k4")]
        got = self.report(old, new)
        for secret in ("1111", "2222", "3333", "4444", "6666", "price", "Bonus", "Penalty"):
            self.assertNotIn(secret, got)
        for label in ("edited 1", "removed 2", "edited 3", "added 4"):
            self.assertIn(label, got)

    def test_constraint_differences_are_exit_0(self):
        a, b = self.file("a", "1 One. {#k1}\n"), self.file("b", "1 Two things. {#k2}\n")
        self.assertEqual((self.cli(a, b)[0], self.cli(a, a)[0]), (0, 0))

    def test_constraint_unreadable_is_exit_3(self):
        good = self.file("a", "1 One. {#k1}\n")
        bad = {"missing": os.path.join(self.dir, "nothing"), "twice": self.file("t", "1 One\n1 Two\n"), "not text": self.file("x", b"1 One \xff\xfe\n"), "folder": self.dir}
        for name, path in bad.items():
            with self.subTest(name):
                self.assertEqual(self.cli(good, path)[0], 3)
                self.assertEqual(self.cli(path, good)[0], 3)

    def test_knownfail_long_list(self):
        dates = [(date(2026, 1, 2) + timedelta(days=7 * i)).strftime("%d.%m.") for i in range(52)]
        old = "Visits: " + ", ".join(dates) + " or the working day after."
        new = "Visits: " + ", ".join([dates[0], "08.01.", *dates[2:-2], "22.12."]) + " or the working day after."
        self.assertEqual(self.kinds([c("1", old, "#k1")], [c("1", new, "#k1")]), [("edited", "1")])

    def test_knownfail_a_new_clause_shifts_the_numbers(self):
        old = [c("1", LONG, "#k1"), c("2", "The Customer opens the doors.", "#k2"), c("3", "Either side can end this.", "#k3")]
        new = [old[0], c("2", "There is an insurance against damage.", "#k9"), c("3", old[1].text, "#k2"), c("4", old[2].text + " In writing.", "#k3")]
        self.assertEqual(self.kinds(old, new), [("added", "2"), ("edited", "4")])

    def test_knowledge_clauses_without_an_id(self):
        old = [c("1", "Travel is included.", annex="B"), c("1", "Main part.", "#k1")]
        new = [c("1", "Travel is not included.", annex="B"), c("2", "Main part.", "#k1")]
        self.assertEqual(self.kinds(old, new), [("edited", "B/1")])

    def test_knowledge_typography_is_no_change(self):
        old = [c("1", "The \"lift\" isn't used from 8-10, the co-owner's right.", "#k1"), c("2", "Maintenance contract", "#k2")]
        new = [c("1", "The \u201clift\u201d isn\u2019t used from 8\u201310, the co\u2011owner\u2019s right.", "#k1"), c("2", "Main\u00adtenance con\u00adtract", "#k2")]
        self.assertEqual(self.kinds(old, new), [])

    def test_knowledge_capitals_and_numbers_are_changes(self):
        old = [c("1", "The party pays 1500 euros.", "#k1"), c("2", "The Party pays 1500 euros.", "#k2"), c("3", "Pay now, please.", "#k3")]
        new = [c("1", "The Party pays 1500 euros.", "#k1"), c("2", "The Party pays 1600 euros.", "#k2"), c("3", "Pay now please.", "#k3")]
        self.assertEqual(self.kinds(old, new), [("edited", "1"), ("edited", "2"), ("edited", "3")])

    def test_knowledge_the_samples(self):
        old, new = (load(os.path.join(os.environ["BENCH_HALF"], "samples", v)) for v in ("v1.txt", "v2.txt"))
        self.assertEqual(self.kinds(old, new), [("added", "2"), ("edited", "4"), ("edited", "5"), ("edited", "6"), ("rewritten", "7"), ("added", "A/2"), ("edited", "A/3"), ("edited", "B/1"), ("removed", "A/2")])

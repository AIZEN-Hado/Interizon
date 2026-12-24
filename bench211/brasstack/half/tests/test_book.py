import os
import shutil
import tempfile
import unittest

from brasstack import Book, BookError
from brasstack.money import number, show

HERE = os.path.dirname(os.path.abspath(__file__))


class BookTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "book.json")
        shutil.copy(os.path.join(HERE, "..", "samples", "march.json"), self.path)
        self.book = Book(self.path)

    def test_save_and_load(self):
        self.book.save()
        again = Book(self.path)
        self.assertEqual((again.next, again.invoices), (self.book.next, self.book.invoices))

    def test_get(self):
        self.assertEqual(self.book.get(1044)["customer"], "Town museum")
        with self.assertRaises(BookError):
            self.book.get(7)

    def test_add(self):
        line = {"text": "Pin", "qty": 2, "price": "1.10", "rate": 25}
        new = {"date": "2025-04-01", "customer": "X", "lines": [line]}
        self.assertEqual(self.book.add(new), 1049)
        self.assertEqual(self.book.add(new), 1050)
        self.assertEqual(self.book.get(1050)["source"], "manual")
        self.assertNotIn("number", new)
        for bad in ([], [{**line, "price": "a lot"}], [{**line, "qty": None}]):
            with self.assertRaises(BookError):
                self.book.add({**new, "lines": bad})
        for field in ("date", "customer"):
            with self.assertRaises(BookError):
                self.book.add({k: v for k, v in new.items() if k != field})
        self.assertEqual(self.book.next, 1051)

    def test_void(self):
        self.book.void(1041)
        self.assertTrue(self.book.get(1041)["void"])
        for n in (1041, 1043, 5):
            with self.assertRaises(BookError):
                self.book.void(n)

    def test_numbers(self):
        self.assertEqual(show(number("1,5")), "1.50")
        for bad in ("", "abc", None, True, "nan"):
            with self.assertRaises(ValueError):
                number(bad)


if __name__ == "__main__":
    unittest.main()

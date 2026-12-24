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

    def test_numbers(self):
        self.assertEqual(show(number("1,5")), "1.50")
        for bad in ("", "abc", None, True, "nan"):
            with self.assertRaises(ValueError):
                number(bad)


if __name__ == "__main__":
    unittest.main()

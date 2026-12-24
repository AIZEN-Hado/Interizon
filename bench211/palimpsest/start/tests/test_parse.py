import unittest

from palimpsest import Clause


class ParseTest(unittest.TestCase):
    def test_label(self):
        self.assertEqual(Clause("", "3.1", "x").label, "3.1")
        self.assertEqual(Clause("A", "2", "x").label, "A/2")


if __name__ == "__main__":
    unittest.main()

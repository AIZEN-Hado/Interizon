import unittest

from palimpsest import Clause, ParseError, parse


class ParseTest(unittest.TestCase):
    def test_parse(self):
        got = parse("TITLE\n\n1 [C] One\ntwo {#k1}\n\n1.1 Three\nANNEX A\n1 Four {#k2}\n")
        self.assertEqual(got, [
            Clause("", "1", "One two", ("C", "#k1")),
            Clause("", "1.1", "Three", ()),
            Clause("A", "1", "Four", ("#k2",)),
        ])

    def test_twice(self):
        with self.assertRaises(ParseError):
            parse("1 One\n1 Two\n")
        self.assertEqual(len(parse("1 One\nANNEX A\n1 Two\n")), 2)

    def test_label(self):
        self.assertEqual(Clause("", "3.1", "x").label, "3.1")
        self.assertEqual(Clause("A", "2", "x").label, "A/2")


if __name__ == "__main__":
    unittest.main()

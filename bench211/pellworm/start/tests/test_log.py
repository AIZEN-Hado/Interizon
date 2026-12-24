import os
import tempfile
import unittest

from pellworm.log import parse_time


class LogTest(unittest.TestCase):
    def write(self, text):
        f = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False)
        self.addCleanup(os.remove, f.name)
        with f:
            f.write(text)
        return f.name

    def test_parse_time(self):
        self.assertEqual(parse_time("1970", "01", "02", "00", "00", "01"), 86401)


if __name__ == "__main__":
    unittest.main()

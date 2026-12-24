import os
import tempfile
import unittest

from pellworm import LogError, Reading, latest, readings
from pellworm.log import parse_time


class LogTest(unittest.TestCase):
    def write(self, text):
        f = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False)
        self.addCleanup(os.remove, f.name)
        with f:
            f.write(text)
        return f.name

    def test_readings(self):
        path = self.write("# log\n\n1970-01-01T00:00:10Z K1 4.5\n1970-01-01T00:00:11Z K2 boot\n1970-01-01T00:00:12Z K2 -18\n")
        self.assertEqual(list(readings(path)), [Reading(10, "K1", 4.5), Reading(12, "K2", -18.0)])
        self.assertEqual([r.time for r in readings(path, "K2")], [12])

    def test_bad_lines(self):
        for bad in ("hello", "1970-01-01T00:00:10Z K1 warm", "1970-13-01T00:00:10Z K1 4", "1970-01-01T00:00:10Z K1 nan"):
            with self.assertRaisesRegex(LogError, "line 2"):
                list(readings(self.write("# x\n" + bad + "\n")))

    def test_latest(self):
        path = self.write("1970-01-01T00:00:10Z K1 4.5\n1970-01-01T00:00:20Z K1 4.6\n")
        self.assertEqual(latest(path), {"K1": Reading(20, "K1", 4.6)})

    def test_parse_time(self):
        self.assertEqual(parse_time("1970", "01", "02", "00", "00", "01"), 86401)


if __name__ == "__main__":
    unittest.main()

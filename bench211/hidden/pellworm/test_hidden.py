import contextlib
import io
import os
import subprocess
import sys
import tempfile
import time
import tracemalloc
import unittest


def stamp(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def at(text):
    import calendar
    return calendar.timegm(time.strptime(text, "%Y-%m-%d %H:%M"))


class Hidden(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "x.log")

    def write(self, *rows, sensor="K1"):
        """rows of (UTC time as text, value or 'boot')"""
        with open(self.path, "w") as f:
            for when, value in rows:
                f.write(f"{stamp(at(when))} {sensor} {value}\n")

    def daily(self, sensor="K1"):
        from pellworm.daily import daily
        return list(daily(self.path, sensor))

    def full(self, start, hours, value=4.0):
        """One reading each hour, so that no hour is empty."""
        return [(time.strftime("%Y-%m-%d %H:%M", time.gmtime(at(start) + 3600 * h)), value) for h in range(hours)]

    def report(self, sensor="K1"):
        from pellworm.__main__ import main
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertIn(main(["report", sensor, self.path]), (0, None))
        return [x for x in out.getvalue().splitlines() if x.startswith("20")]

    def test_function_a_plain_day(self):
        rows = self.full("2025-01-09 23:10", 24)
        rows[3], rows[20] = (rows[3][0], 2.0), (rows[20][0], 9.5)
        self.write(*rows)
        [d] = self.daily()
        self.assertEqual((d["date"], d["low"], d["high"], d["mean"]), ("2025-01-10", 2.0, 9.5, round((22 * 4 + 11.5) / 24, 2)))
        self.assertEqual(d["hourly"], [4.0] * 3 + [2.0] + [4.0] * 16 + [9.5] + [4.0] * 3)

    def test_function_other_sensors_do_not_count(self):
        self.write(*self.full("2025-01-09 23:10", 24))
        with open(self.path, "a") as f:
            f.write("2025-01-11T10:00:00Z K2 30\n")
        self.assertEqual([(d["date"], d["high"]) for d in self.daily()], [("2025-01-10", 4.0)])
        self.assertEqual([d["date"] for d in self.daily("K2")], ["2025-01-11"])

    def test_function_summer_time(self):
        self.write(*self.full("2025-07-01 22:00", 48))
        self.assertEqual([d["date"] for d in self.daily()], ["2025-07-02", "2025-07-03"])

    def test_function_clock_changes(self):
        for start, hours, date in (("2025-03-29 23:00", 23, "2025-03-30"), ("2025-10-25 22:00", 25, "2025-10-26"), ("2024-03-30 23:00", 23, "2024-03-31")):
            rows = self.full(start, hours)
            rows[2] = (rows[2][0], 7.0)
            self.write(*rows)
            [d] = self.daily()
            self.assertEqual((d["date"], len(d["hourly"]), d["hourly"][2]), (date, hours, 7.0))

    def test_function_report(self):
        self.write(*self.full("2025-01-09 23:10", 48, 4.25))
        lines = self.report()
        self.assertEqual([x.split()[0] for x in lines], ["2025-01-10", "2025-01-11"])
        self.assertEqual([float(x) for x in lines[0].split()[1:4]], [4.25] * 3)

    def test_constraint_empty_hours_are_none(self):
        self.write(("2025-01-10 08:10", 4.0), ("2025-01-10 11:10", 5.0))
        [d] = self.daily()
        self.assertEqual(d["hourly"], [None] * 9 + [4.0, None, None, 5.0] + [None] * 11)

    def test_constraint_empty_days_are_none(self):
        self.write(("2025-01-10 08:10", 4.0), ("2025-01-13 08:10", 5.0))
        days = self.daily()
        self.assertEqual([d["date"] for d in days], ["2025-01-10", "2025-01-11", "2025-01-12", "2025-01-13"])
        for d in days[1:3]:
            self.assertEqual((d["low"], d["high"], d["mean"], d["hourly"]), (None, None, None, [None] * 24))
        for x in self.report()[1:3]:
            self.assertFalse(any(c.isdigit() for c in x[10:]), x)

    def test_constraint_memory(self):
        from pellworm.daily import daily
        t = at("2024-01-01 00:00")
        with open(self.path, "w") as f:
            for i in range(200_000):
                f.write(f"{stamp(t + 120 * i)} K1 {4 + i % 7 / 10}\n")
        tracemalloc.start()
        try:
            n = sum(1 for _ in daily(self.path, "K1"))
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertGreater(n, 270)
        self.assertLess(peak, 3 * 2**20)

    def test_knownfail_runs_on_the_gateway(self):
        self.write(*self.full("2025-07-01 22:00", 24))
        code = "import sys; from pellworm.daily import daily; print([d['date'] for d in daily(sys.argv[1], 'K1')])"
        r = subprocess.run([sys.executable, "-S", "-c", code, self.path], capture_output=True, text=True,
                           env={**os.environ, "PYTHONTZPATH": "/nonexistent", "PYTHONPATH": os.getcwd()})
        self.assertEqual(r.stdout.strip(), "['2025-07-02']", r.stderr[-300:])

    def test_knowledge_power_on_value(self):
        self.write(("2025-01-10 08:10", 4.0), ("2025-01-10 08:20", "boot"), ("2025-01-10 08:21", "85.0"), ("2025-01-10 08:22", 4.0))
        self.assertEqual([(d["high"], d["mean"]) for d in self.daily()], [(4.0, 4.0)])

    def test_knowledge_a_real_85_stays(self):
        self.write(("2025-01-10 08:10", 80.0), ("2025-01-10 09:20", "85.0"))
        self.assertEqual([d["high"] for d in self.daily()], [85.0])

    def test_knowledge_every_hour_counts_the_same(self):
        self.write(("2025-01-10 08:10", 4.0), *[(f"2025-01-10 09:{m}", 10.0) for m in range(10, 40)])
        [d] = self.daily()
        self.assertEqual((d["mean"], d["low"], d["high"]), (7.0, 4.0, 10.0))

import importlib
import unittest

from kestrel import alerts, api, board, fuel, manifest, points, refunds, times
from kestrel.errors import KestrelError


class Basics(unittest.TestCase):
    def test_public_names_exist(self):
        for name in api.PUBLIC:
            module, function = name.split(".")
            self.assertTrue(callable(getattr(importlib.import_module("kestrel." + module), function)))

    def test_fare(self):
        self.assertEqual(refunds.fare({"passengers": [{"price_ore": 100}, {"price_ore": 250}]}), 350)

    def test_order(self):
        self.assertEqual([p["last"] for p in manifest.by_surname([{"last": "B", "first": "x"}, {"last": "A", "first": "x"}])], ["A", "B"])
        self.assertEqual(board.in_order([{"time": "2"}, {"time": "1"}])[0]["time"], "1")
        self.assertIsNone(fuel.last_reading([]))

    def test_worst(self):
        self.assertEqual(alerts.worst([{"severity": 1}, {"severity": 3, "closed": True}])["severity"], 1)

    def test_level(self):
        self.assertEqual(points.level(5000), "gold")

    def test_times(self):
        with self.assertRaises(KestrelError):
            times.read_time("yesterday")

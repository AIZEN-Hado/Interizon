import os
import tempfile
import unittest

from tidegate import Queue
from tidegate.queue import UnknownJob

T = 1_760_000_000


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.q = Queue(os.path.join(self.dir.name, "q.sqlite"))
        self.addCleanup(self.q.close)

    def test_add_and_get(self):
        i = self.q.add("label-print", {"tray": 4}, T, priority=2)
        job = self.q.get(i)
        self.assertEqual(job["payload"], {"tray": 4})
        self.assertEqual((job["state"], job["priority"], job["due"]), ("waiting", 2, T))

    def test_unknown(self):
        with self.assertRaises(UnknownJob):
            self.q.get("nope")

    def test_list_by_state(self):
        self.q.add("a", {}, T, id="x")
        self.q.add("b", {}, T + 1, id="y")
        self.assertEqual([j["id"] for j in self.q.list()], ["x", "y"])
        self.assertEqual(self.q.list("done"), [])

import os
import tempfile
import unittest

from tidegate import Queue
from tidegate.queue import NotRunning, UnknownJob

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

    def test_claim_order(self):
        self.q.add("a", {}, T, id="late")
        self.q.add("a", {}, T - 5, id="early")
        self.q.add("a", {}, T, id="urgent", priority=3)
        self.q.add("a", {}, T, id="future", due=T + 60)
        got = [self.q.claim(T)["id"] for _ in range(3)]
        self.assertEqual(got, ["urgent", "early", "late"])
        self.assertIsNone(self.q.claim(T))
        self.assertEqual(self.q.claim(T + 60)["id"], "future")

    def test_finish(self):
        self.q.add("a", {}, T, id="x")
        self.q.claim(T)
        self.q.finish("x", T + 3)
        self.assertEqual(self.q.get("x")["state"], "done")
        self.assertEqual(len(self.q.attempts("x")), 1)
        with self.assertRaises(NotRunning):
            self.q.finish("x", T + 4)

    def test_list_by_state(self):
        self.q.add("a", {}, T, id="x")
        self.q.add("b", {}, T + 1, id="y")
        self.assertEqual([j["id"] for j in self.q.list()], ["x", "y"])
        self.assertEqual(self.q.list("done"), [])

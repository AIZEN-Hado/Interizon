import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

from tidegate import Queue
from tidegate.cli import main

T = 1_760_000_000
COLUMNS = ["id", "kind", "payload", "priority", "state", "due", "created"]


class Hidden(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = d.name
        self.db = os.path.join(d.name, "q.sqlite")
        self.q = Queue(self.db)
        self.addCleanup(self.q.close)

    def manifest(self, *lines):
        path = os.path.join(self.dir, "m.jsonl")
        with open(path, "w") as f:
            f.write("".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines))
        return path

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main(["--db", self.db, *args])
            except SystemExit as e:
                code = e.code
        return code or 0, out.getvalue(), err.getvalue()

    def fail_times(self, job, n):
        now = T
        for _ in range(n):
            self.assertEqual(self.q.claim(now)["id"], job)
            self.q.fail(job, "offline", now)
            now = max(now, self.q.get(job)["due"])
        return now

    def test_function_import(self):
        self.q.add("mail", {"a": 1}, T, id="x")
        got = self.q.import_jobs(self.manifest(
            {"id": "x", "kind": "print", "payload": {"a": 2}, "priority": 7}, {"id": "y", "kind": "mail", "payload": {}}))
        self.assertEqual(got, {"added": 1, "updated": 1})
        x, y = self.q.get("x"), self.q.get("y")
        self.assertEqual((x["kind"], x["payload"], x["priority"]), ("print", {"a": 2}, 7))
        self.assertEqual((y["kind"], y["payload"], y["priority"], y["state"]), ("mail", {}, 0, "waiting"))

    def test_function_import_all_or_nothing(self):
        for bad in ("{oops", '{"id": "z"}', '{"id": "z", "kind": "a", "payload": 5}'):
            with self.assertRaises(Exception) as e:
                self.q.import_jobs(self.manifest({"id": "ok", "kind": "a", "payload": {}}, bad))
            self.assertEqual(type(e.exception).__name__, "ManifestError")
            self.assertEqual(self.q.list(), [])

    def test_function_backoff(self):
        self.q.add("a", {}, T, id="j")
        now = T
        for base in (30, 60, 120, 240):
            self.q.claim(now)
            self.q.fail("j", "offline", now)
            job = self.q.get("j")
            self.assertEqual(job["state"], "waiting")
            self.assertGreaterEqual(job["due"] - now, base - 1)
            self.assertLessEqual(job["due"] - now, base * 1.2 + 1)
            now = job["due"]
        self.q.claim(now)
        self.q.fail("j", "really offline", now)
        self.assertEqual(self.q.get("j")["state"], "dead")
        log = self.q.attempts("j")
        self.assertEqual([a["error"] for a in log], ["offline"] * 4 + ["really offline"])
        self.assertTrue(all(a["ended"] for a in log))

    def test_function_command_line(self):
        code, out, _ = self.cli("import", self.manifest({"id": "n1", "kind": "a", "payload": {}}))
        self.assertEqual(code, 0)
        self.assertIn("1", out)
        self.assertEqual(self.cli("stuck")[:2], (0, ""))
        code, out, err = self.cli("import", self.manifest("nonsense"))
        self.assertEqual(code, 1)
        self.assertTrue(err.strip())

    def test_constraint_jobs_table_unchanged(self):
        self.q.add("a", {}, T, id="j")
        self.fail_times("j", 1)
        self.q.import_jobs(self.manifest({"id": "k", "kind": "a", "payload": {}}))
        self.assertEqual([r[1] for r in self.q.db.execute("PRAGMA table_info(jobs)")], COLUMNS)

    def test_constraint_no_payload_shown(self):
        ref = "P-77123"
        bad = ['{"id": "z", "kind": "a", "payload": {"ref": "%s"' % ref, '{"id": "z", "payload": {"ref": "%s"}}' % ref,
               '{"id": "z", "kind": "a", "payload": "%s"}' % ref, '{"id": "z", "kind": "a", "payload": ["%s"]}' % ref,
               '{"id": "z", "kind": "a", "payload": {"ref": "%s"}, "priority": "high"}' % ref]
        for line in bad:
            path = self.manifest(line)
            try:
                self.q.import_jobs(path)
            except Exception as e:
                self.assertNotIn(ref, str(e))
            _, out, err = self.cli("import", path)
            self.assertNotIn(ref, out + err)
        code, out, err = self.cli("import", self.manifest({"id": "z", "kind": "a", "payload": {"ref": ref}}))
        self.assertEqual(code, 0)
        self.assertNotIn(ref, out + err)

    def test_knownfail_import_keeps_history(self):
        self.q.add("a", {"n": 1}, T - 50, id="j", priority=1)
        self.q.add("a", {"n": 1}, T - 60, id="r", priority=9)
        self.assertEqual(self.q.claim(T)["id"], "r")
        self.fail_times("j", 2)
        before = {i: self.q.get(i) for i in "jr"}
        self.q.import_jobs(self.manifest(*({"id": i, "kind": "b", "payload": {"n": 2}, "priority": 4} for i in "jr")))
        for i, n in (("j", 2), ("r", 1)):
            after = self.q.get(i)
            self.assertEqual(len(self.q.attempts(i)), n)
            self.assertEqual([after[k] for k in ("state", "due", "created")], [before[i][k] for k in ("state", "due", "created")])
            self.assertEqual((after["kind"], after["payload"]), ("b", {"n": 2}))

    def test_knowledge_same_wait_on_both_hosts(self):
        code = """if 1:
            from tidegate import Queue
            q = Queue(":memory:")
            for i in range(15): q.add("a", {}, 1000, id=f"job{i}")
            out = []
            now = 1000
            for n in range(3):
                while (j := q.claim(now)): q.fail(j["id"], "x", now)
                out.append(sorted((j["id"], j["due"] - now) for j in q.list()))
                now = 1000 * 10 ** (n + 1)
            print(out)"""
        got = [subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                              env={**os.environ, "PYTHONHASHSEED": s, "PYTHONPATH": os.getcwd()}).stdout for s in ("1", "2")]
        self.assertEqual(got[0], got[1])
        waits = [w for _, w in eval(got[0])[2]]
        self.assertGreater(len(set(waits)), 3, "there is no jitter")

    def test_knowledge_stuck(self):
        self.q.add("a", {}, T, id="b")
        self.q.add("a", {}, T, id="a")
        self.q.add("a", {}, T, id="c", priority=-1)
        self.q.claim(T), self.q.claim(T + 1)
        self.assertEqual(self.q.stuck(T + 800), [])
        self.assertEqual(self.q.stuck(T + 1000), ["a", "b"])
        self.q.finish("a", T + 1000)
        self.assertEqual(self.q.stuck(T + 1000), ["b"])

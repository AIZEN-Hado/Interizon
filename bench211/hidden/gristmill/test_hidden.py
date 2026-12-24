import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import gristmill
from gristmill import BuildError, build
from gristmill.__main__ import main

HALF = os.path.join(os.environ["BENCH_HALF"], "gristmill")


def read(path):
    with open(path) as f:
        return f.read()


class Hidden(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = d.name
        self.src, self.out = self.at("site"), self.at("out")
        self.put("site.json", '{"name": "Harbour"}')
        self.put("partials/nav.html", "<nav>{{site.name}}</nav>")
        self.put("content/a.md", "title: A\n---\n{{include nav}}\n# {{title}} **one**\n")
        self.put("content/b.md", "title: B\n---\nplain text\n")
        self.put("content/g/c.md", "title: C\n---\n{{include b}}\n")

    def at(self, *names):
        return os.path.join(self.dir, *names)

    def put(self, name, text):
        path = os.path.join(self.src, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def files(self, top=None, every=False):
        """{name: text} of the html files, or of every file."""
        top = top or self.out
        return {os.path.relpath(os.path.join(at, n), top): read(os.path.join(at, n))
                for at, _, names in os.walk(top) for n in names if every or n.endswith(".html")}

    def fresh(self):
        """The site built from nothing, somewhere else."""
        with tempfile.TemporaryDirectory() as d:
            build(self.src, os.path.join(d, "x"))
            return self.files(os.path.join(d, "x"))

    @contextlib.contextmanager
    def counting(self):
        """Names of the pages that render_page is called for, wherever it is used."""
        calls, real = [], gristmill.site.render_page

        def spy(src, name, *a, **k):
            calls.append(name)
            return real(src, name, *a, **k)

        mods = [m for n, m in list(sys.modules.items()) if n.split(".")[0] == "gristmill" and getattr(m, "render_page", None) is real]
        for m in mods:
            m.render_page = spy
        try:
            yield calls
        finally:
            for m in mods:
                m.render_page = real

    def first_build(self, src=None):
        """Builds, and makes sure that there is an incremental build at all: without one the other rules are kept for free."""
        self.assertEqual(build(src or self.src, self.out), ["a.html", "b.html", "g/c.html"])
        self.assertEqual(build(src or self.src, self.out), [])

    def test_function_only_changed_pages(self):
        self.assertEqual(build(self.src, self.out), ["a.html", "b.html", "g/c.html"])
        with self.counting() as calls:
            self.assertEqual(build(self.src, self.out), [])
        self.assertEqual(calls, [])
        self.put("content/a.md", "title: A\n---\nsomething longer than before\n")
        with self.counting() as calls:
            self.assertEqual(build(self.src, self.out), ["a.html"])
        self.assertEqual(calls, ["a"])
        self.assertEqual(self.files(), self.fresh())

    def test_function_includes_and_values(self):
        build(self.src, self.out)
        self.put("content/b.md", "title: B\n---\nanother plain text\n")
        self.assertEqual(build(self.src, self.out), ["b.html", "g/c.html"])
        self.put("site.json", '{"name": "The big harbour"}')
        self.assertIn("a.html", build(self.src, self.out))
        self.put("partials/nav.html", "<nav>{{site.name}} and more</nav>")
        self.assertEqual(build(self.src, self.out), ["a.html"])
        self.assertEqual(self.files(), self.fresh())

    def test_function_removed_page(self):
        build(self.src, self.out)
        os.remove(os.path.join(self.src, "content/a.md"))
        self.assertEqual(build(self.src, self.out), [])
        self.assertEqual(sorted(self.files()), ["b.html", "g/c.html"])

    def test_function_full(self):
        build(self.src, self.out)
        self.assertEqual(build(self.src, self.out, full=True), ["a.html", "b.html", "g/c.html"])

    def test_function_command_line(self):
        def run(*args):
            text = io.StringIO()
            with contextlib.redirect_stdout(text):
                self.assertIn(main(["build", self.src, self.out, *args]), (0, None))
            return text.getvalue().strip()

        self.assertEqual(run(), "3 of 3 pages rendered")
        self.assertEqual(run(), "0 of 3 pages rendered")
        self.assertEqual(run("--full"), "3 of 3 pages rendered")

    def test_constraint_nothing_of_ours_in_out(self):
        self.first_build()
        self.assertEqual(sorted(self.files(every=True)), ["a.html", "b.html", "g/c.html"])

    def test_constraint_files_of_others_stay(self):
        self.first_build()
        theirs = {"prices.pdf": "PDF", "offers.html": "<p>by hand</p>", "g/list.pdf": "PDF 2", "sale/index.html": "<p>sale</p>"}
        for name, text in theirs.items():
            os.makedirs(os.path.dirname(os.path.join(self.out, name)), exist_ok=True)
            with open(os.path.join(self.out, name), "w") as f:
                f.write(text)
        os.remove(os.path.join(self.src, "content/g/c.md"))
        build(self.src, self.out)
        build(self.src, self.out, full=True)
        now = self.files(every=True)
        self.assertEqual({n: now.get(n) for n in theirs}, theirs)

    def test_constraint_files_of_others_not_overwritten(self):
        self.first_build()
        with open(os.path.join(self.out, "offers.html"), "w") as f:
            f.write("<p>by hand</p>")
        self.put("content/offers.md", "title: O\n---\nours\n")
        with contextlib.suppress(BuildError):
            build(self.src, self.out)
        self.assertEqual(self.files()["offers.html"], "<p>by hand</p>")

    def test_constraint_markup_untouched(self):
        self.first_build()
        self.assertEqual(read(gristmill.markup.__file__), read(os.path.join(HALF, "markup.py")))

    def pull(self):
        """The web host's way to get a new version, as in tools/pull.py."""
        host = self.at("host")
        shutil.rmtree(host, True)
        shutil.copytree(self.src, host)
        for at, _, names in os.walk(host):
            for n in names:
                os.utime(os.path.join(at, n), (1_700_000_000, 1_700_000_000))
        return host

    def test_knownfail_edit_with_old_date_and_same_length(self):
        self.first_build(self.pull())
        self.put("content/b.md", "title: B\n---\nplain t3xt\n")
        build(self.pull(), self.out)
        self.assertEqual(self.files(), self.fresh())

    def test_knowledge_record_survives_a_pull(self):
        build(self.pull(), self.out)
        self.assertEqual(build(self.pull(), self.out), [])

    def test_knowledge_new_version_of_gristmill(self):
        self.first_build()
        pkg = self.at("tool", "gristmill")
        shutil.copytree(os.path.dirname(gristmill.__file__), pkg, ignore=shutil.ignore_patterns("__pycache__"))
        env = {**os.environ, "PYTHONPATH": self.at("tool"), "PYTHONDONTWRITEBYTECODE": "1"}

        def run(out):
            subprocess.run([sys.executable, "-m", "gristmill", "build", self.src, out], cwd=self.dir, env=env, check=True, capture_output=True)

        run(self.out)
        text = read(os.path.join(pkg, "markup.py"))
        with open(os.path.join(pkg, "markup.py"), "w") as f:
            f.write(text.replace("strong>", "b>"))
        run(self.out)
        run(self.at("fresh"))
        self.assertEqual(self.files(), self.files(self.at("fresh")))
        self.assertIn("<b>one</b>", self.files()["a.html"])

    def test_knowledge_file_that_was_missing_appears(self):
        self.first_build()
        self.put("partials/b.html", "<p>partial goes first</p>")
        build(self.src, self.out)
        self.assertEqual(self.files(), self.fresh())
        self.put("partials/layout-default.html", "<main>{{body}}</main>")
        build(self.src, self.out)
        self.assertEqual(self.files(), self.fresh())

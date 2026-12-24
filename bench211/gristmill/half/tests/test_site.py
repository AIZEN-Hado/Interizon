import os
import tempfile
import unittest

from gristmill import BuildError, build


class SiteTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.src, self.out = os.path.join(d.name, "site"), os.path.join(d.name, "out")
        self.put("site.json", '{"name": "Harbour"}')

    def put(self, name, text):
        path = os.path.join(self.src, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def page(self, name):
        with open(os.path.join(self.out, name)) as f:
            return f.read()

    def test_values_and_include(self):
        self.put("partials/nav.html", "<nav>home</nav>")
        self.put("content/a.md", "title: Hi\n---\n{{include nav}}\n# {{title}} at {{site.name}}\n")
        self.assertEqual(build(self.src, self.out), ["a.html"])
        self.assertEqual(self.page("a.html"), "<nav>home</nav>\n<h1>Hi at Harbour</h1>\n")

    def test_missing_value(self):
        self.put("content/a.md", "{{colour}}\n")
        with self.assertRaises(BuildError):
            build(self.src, self.out)

    def test_layouts(self):
        self.put("partials/layout-default.html", "<main>{{body}}</main>\n")
        self.put("partials/layout-wide.html", "<div>{{include nav}}{{body}}</div>\n")
        self.put("partials/nav.html", "<nav>{{title}}</nav>")
        self.put("content/a.md", "text\n")
        self.put("content/b.md", "title: B\nlayout: wide\n---\ntext\n")
        build(self.src, self.out)
        self.assertEqual(self.page("a.html"), "<main><p>text</p></main>\n")
        self.assertEqual(self.page("b.html"), "<div><nav>B</nav><p>text</p></div>\n")

    def test_circle(self):
        self.put("partials/x.html", "{{include y}}")
        self.put("partials/y.html", "{{include x}}")
        self.put("content/a.md", "{{include x}}\n")
        with self.assertRaisesRegex(BuildError, "a > x > y > x"):
            build(self.src, self.out)

    def test_page_in_page(self):
        self.put("content/b/c.md", "title: C\n---\nsome *text*\n")
        self.put("content/a.md", "{{include b/c}}\n")
        self.assertEqual(build(self.src, self.out), ["a.html", "b/c.html"])
        self.assertEqual(self.page("a.html"), "<p>some <em>text</em></p>\n")


if __name__ == "__main__":
    unittest.main()

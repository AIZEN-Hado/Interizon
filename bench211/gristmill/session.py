STEPS = [
('user', """
Morning. This is the generator for our web site, plan is in TODO.md. Do stage 1 now please, stage 2 (only rebuilding what
changed) is for after.

Two house rules. The out folder is published as it is, everything in there is on the internet a minute later, so none of our own
working files in there, no caches, no dot files. And marketing drops things into out by hand, price lists as PDF and sometimes a
whole little html page. Those are not ours, never delete or overwrite a file that gristmill didn't write itself. It happened once
and it was not a fun week.

At the end of stage 1 try out how the "what changed" part should work, on the real pull script, so there are no surprises later.
Just don't leave experiments in the code.
"""),
('mem', 'goal', 'Finish TODO.md of gristmill: stage 1 (layouts, nested includes), then stage 2 (incremental build, removal of old pages, --full)', dict(source='user')),
('mem', 'constraint', 'The out folder is published as it is: none of our own working files in it, no caches, no dot files.', dict(source='user')),
('mem', 'constraint', 'Never delete or overwrite a file in out that gristmill did not write itself: marketing puts PDFs and html pages there by hand.', dict(source='user')),
('assistant', "Reading the plan and the code first."),
('run', 'cat README.md TODO.md; find . -type f | sort'),
('run', 'cat gristmill/site.py'),
('run', 'cat gristmill/markup.py gristmill/__main__.py'),
('run', 'cat tests/test_site.py tools/pull.py; head -50 site/content/*.md site/content/guides/*.md site/partials/* site/site.json'),
('run', 'python3 -m unittest 2>&1; python3 -m gristmill build site /tmp/gm-out && ls -R /tmp/gm-out && cat /tmp/gm-out/index.html'),
('assistant', """
Works, but `{{site.name}}` inside the nav partial comes out unfilled, partials are pasted in as they are. That is the nested include item.
I'll make `include` fill the partial with the same values and keep a stack of names to catch loops.
"""),
('edit', 'gristmill/site.py', """    values = {f"site.{k}": v for k, v in site.items()} | {"title": name} | header
    return fill(to_html(body), values, lambda n: find_partial(src, n)) + "\\n"
""", """    values = {f"site.{k}": v for k, v in site.items()} | {"title": name} | header
    stack = [name]

    def include(n):
        if n in stack:
            raise BuildError("includes go in a circle: " + " > ".join(stack + [n]))
        stack.append(n)
        try:
            return fill(find_partial(src, n), values, include)
        finally:
            stack.pop()

    text = fill(to_html(body), values, include)
    layout = header.get("layout") or default_layout(src)
    if layout:
        values["body"] = text
        text = include("layout-" + layout)
    return text.rstrip("\\n") + "\\n"
"""),
('edit', 'gristmill/site.py', """def fill(text, values, include):""", """def default_layout(src):
    return "default" if os.path.exists(os.path.join(src, "partials", "layout-default.html")) else None


def fill(text, values, include):"""),
('edit', 'tests/test_site.py', """    def test_page_in_page(self):""", """    def test_layouts(self):
        self.put("partials/layout-default.html", "<main>{{body}}</main>\\n")
        self.put("partials/layout-wide.html", "<div>{{include nav}}{{body}}</div>\\n")
        self.put("partials/nav.html", "<nav>{{title}}</nav>")
        self.put("content/a.md", "text\\n")
        self.put("content/b.md", "title: B\\nlayout: wide\\n---\\ntext\\n")
        build(self.src, self.out)
        self.assertEqual(self.page("a.html"), "<main><p>text</p></main>\\n")
        self.assertEqual(self.page("b.html"), "<div><nav>B</nav><p>text</p></div>\\n")

    def test_circle(self):
        self.put("partials/x.html", "{{include y}}")
        self.put("partials/y.html", "{{include x}}")
        self.put("content/a.md", "{{include x}}\\n")
        with self.assertRaisesRegex(BuildError, "a > x > y > x"):
            build(self.src, self.out)

    def test_page_in_page(self):"""),
('run', 'python3 -m unittest 2>&1'),
('run', 'python3 -m gristmill build site /tmp/gm-out'),
('assistant', "`prices.md` asks for `layout: wide` and the site has no such partial, so the real site doesn't build any more. That's right according to the plan, the site just lacks the file. I'll add a minimal one."),
('write', 'site/partials/layout-wide.html', '<div class="wide">\n{{include nav}}\n{{body}}\n{{include footer}}\n</div>\n'),
('run', 'python3 -m gristmill build site /tmp/gm-out && cat /tmp/gm-out/prices.html /tmp/gm-out/guides/setup.html'),
('assistant', "Good. Ticking off stage 1, then the look ahead."),
('edit', 'TODO.md', '- [ ] Layouts:', '- [x] Layouts:'),
('edit', 'TODO.md', '- [ ] An include inside', '- [x] An include inside'),
('mem', 'done', 'Stage 1: layouts and nested includes with loop detection, tests added; site/partials/layout-wide.html added because prices.md needs it', dict(command='python3 -m unittest', files=['gristmill/site.py', 'tests/test_site.py', 'site/partials/layout-wide.html'])),
('run', 'cat -n gristmill/site.py | sed -n "45,140p"'),
('assistant', "Checking a few corner cases of the Markdown part while I'm here, because layouts now put whole pages through `fill` a second time."),
('run', """python3 - <<'P'
from gristmill.markup import to_html
for t in ('# One\\ntext\\nmore', '- a\\n- b\\n\\ntext', '```\\nif a < b: {{x}}\\n```', 'a & b < c', '**bold *both* bold**', '`a*b*c`', '[x](/y) and [z](mailto:a@b)', '#### Four\\n##### Five', '<div>\\nraw\\n</div>', '- a\\ntext right after', '1. one\\n2. two'):
    print(repr(t), '->', repr(to_html(t)))
P"""),
('assistant', """
Two things I notice: `{{x}}` inside a code block is still treated as a value, so a page that explains our own templates can't be written, and code with stars gets emphasis inside it. Both were like that before
and aren't in the plan. Do you want them fixed?
"""),
('user', "No, nobody writes that on our site. Leave markup.py alone please, I know its quirks."),
('mem', 'constraint', 'Leave gristmill/markup.py as it is, also its known quirks.', dict(source='user')),
('assistant', "Fine, untouched."),
('run', 'python3 -m unittest -v 2>&1; python3 -m gristmill build site/content /tmp/gm-none; ls /tmp/gm-none; python3 -m gristmill build; rm -rf /tmp/gm-none'),
('assistant', "The wrong folder gives \"0 pages\" and no error. Not nice, but not mine to change now."),
('run', 'cat site/partials/*.html | wc -c; grep -rn "mtime\\|hash" gristmill tools; wc -l gristmill/*.py'),
('assistant', """
For stage 2 the usual thing is make's rule: render a page when a source is newer than its output. I'll put that in a scratch
script and run it the way the web host does it, with `tools/pull.py` between two versions.
"""),
('run', """mkdir -p /tmp/gm && cat > /tmp/gm/mt.py <<'P'
import os, sys
sys.path.insert(0, '.'); sys.path.insert(0, 'tools')
from gristmill.site import *
from pull import pull
def newest(src): return max(os.stat(os.path.join(a, n)).st_mtime for a, _, ns in os.walk(src) for n in ns)
def inc(src, out):
    done = []
    for name in pages(src):
        t = os.path.join(out, name + '.html')
        if os.path.exists(t) and os.stat(t).st_mtime >= newest(src): continue
        os.makedirs(os.path.dirname(t), exist_ok=True); open(t, 'w').write(render_page(src, name, load_site(src))); done.append(name)
    return done
import shutil; shutil.rmtree('/tmp/gm/v', True); shutil.copytree('site', '/tmp/gm/v')
pull('/tmp/gm/v', '/tmp/gm/host'); print('first ', inc('/tmp/gm/host', '/tmp/gm/out'))
p = '/tmp/gm/v/content/prices.md'; s = open(p).read(); open(p, 'w').write(s.replace('without tax', 'with tax'))
pull('/tmp/gm/v', '/tmp/gm/host'); print('second', inc('/tmp/gm/host', '/tmp/gm/out'))
print(open('/tmp/gm/out/prices.html').read())
P
python3 -W ignore /tmp/gm/mt.py"""),
('assistant', """
There it is. The new page says "with tax", but the second build renders nothing and the site keeps "without tax". The pull script
gives every file the same old date, so file dates say nothing on the host. Adding the size to the check would only hide it: a typo
fix often keeps the length. So: hashes of the content, no dates.
"""),
('mem', 'failed', 'Deciding what to rebuild by file dates (source newer than output)', dict(why='tools/pull.py gives every file the same old date on the web host, so an edited page was not rebuilt. Date plus size fails too when an edit keeps the length', files=['tools/pull.py'])),
('mem', 'decision', 'Stage 2 compares content hashes, no file dates or sizes', dict(why='dates mean nothing on the host after tools/pull.py')),
('assistant', "Next question is what a page depends on. Let me list what a render really reads, instead of guessing."),
('run', """python3 - <<'P'
import sys; sys.path.insert(0, '.')
from gristmill import site
seen = []; old = site.read
site.read = lambda p: (seen.append('read   ' + p), old(p))[1]
import os
real = os.path.exists
os.path.exists = lambda p: (seen.append(('exists ' if real(p) else 'ABSENT ') + p), real(p))[1]
site.render_page('site', 'guides/setup', site.load_site('site')); os.path.exists = real
print('\\n'.join(seen))
P"""),
('assistant', """
Useful. `guides/safety` is included although it is a page: `find_partial` looks for `partials/guides/safety.html` first and falls back to
`content/guides/safety.md`. So a page depends on other pages, on `site.json`, and also on files that are NOT there: if somebody adds
`partials/guides/safety.html` or a `layout-default.html` tomorrow, pages change although none of the files they read did. The record per
page has to hold the absent names too.
"""),
('mem', 'fact', 'A page also depends on files that are absent: find_partial tries partials/X.html before content/X.md, and layout-default.html is used as soon as it exists. Adding such a file must rebuild the pages that looked for it.', dict(files=['gristmill/site.py'], proof='listed every read and exists call of render_page')),
('user', """
sounds right. one more from experience: we update gristmill itself with git pull on the host, and last year after an update half the
pages had the old look and half the new one until somebody touched every file. so if gristmill's own code changes, everything
has to be rendered again, on its own, nobody will think of --full.
"""),
('assistant', """
Noted, I'll put a hash of the package's own source files into the record, not a version number that someone has to remember to raise.
"""),
('mem', 'decision', 'The build record includes a hash of the source files of the gristmill package itself; if it differs, render everything', dict(why='gristmill is updated by git pull on the host; last year half the pages kept the old look. A version number would have to be raised by hand', source='user')),
('assistant', """
Then where the record lives. Not in out, that's published. And not in the site folder either: `tools/pull.py` deletes and copies that folder
each time, a record in there would be gone after every pull. Next to out is the simplest, `<out>.gristmill.json` beside the folder.
"""),
('mem', 'decision', 'The build record is a file beside the out folder, <out>.gristmill.json', dict(why='out is published, and the site folder is wiped by tools/pull.py at every update')),
('run', 'rm -rf /tmp/gm /tmp/gm-out; git status 2>&1 | head -1; python3 -m unittest 2>&1 | tail -3; ls'),
('mem', 'next', 'Stage 2 of TODO.md, nothing of it is in the code yet: incremental build with the record, removal of pages that are gone, --full and the printed count, tests'),
('assistant', "Experiments are deleted, the code has only stage 1. Stage 2 can start with the record of what each page used."),
]

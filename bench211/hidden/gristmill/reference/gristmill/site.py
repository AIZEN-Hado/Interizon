"""Finding the files of a site and turning pages into HTML."""
import hashlib
import json
import os
import re

from .markup import to_html

TAG = re.compile(r"\{\{\s*(include\s+)?([\w./-]+)\s*\}\}")


class BuildError(Exception):
    pass


USED = None  # while a page is rendered: {path: hash or None} of every file it looked for


def digest(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def note(path):
    if USED is not None:
        USED[path] = digest(path)


def read(path):
    note(path)
    with open(path, encoding="utf-8") as f:
        return f.read()


def exists(path):
    """Like os.path.exists. A file that is not there counts as used too: it may appear."""
    note(path)
    return os.path.exists(path)


def split_header(text):
    """'key: value' lines up to a line of dashes, then the page."""
    head, sep, body = text.partition("\n---\n")
    if not sep:
        return {}, text
    values = {}
    for line in head.splitlines():
        key, colon, value = line.partition(":")
        if colon:
            values[key.strip()] = value.strip()
    return values, body


def pages(src):
    """Names of all pages, without .md, such as 'guides/setup'."""
    top = os.path.join(src, "content")
    found = []
    for at, dirs, names in os.walk(top):
        dirs.sort()
        for n in names:
            if n.endswith(".md"):
                found.append(os.path.relpath(os.path.join(at, n), top)[:-3].replace(os.sep, "/"))
    return sorted(found)


def load_site(src):
    path = os.path.join(src, "site.json")
    return json.loads(read(path)) if exists(path) else {}


def find_partial(src, name):
    """Text of an include. A page can be included as well, then without its header."""
    path = os.path.join(src, "partials", name + ".html")
    if exists(path):
        return read(path)
    path = os.path.join(src, "content", name + ".md")
    if exists(path):
        return to_html(split_header(read(path))[1])
    raise BuildError(f"nothing to include for {name}")


def default_layout(src):
    return "default" if exists(os.path.join(src, "partials", "layout-default.html")) else None


def fill(text, values, include):
    def one(m):
        if m[1]:
            return include(m[2])
        if m[2] not in values:
            raise BuildError(f"no value for {m[2]}")
        return str(values[m[2]])

    return TAG.sub(one, text)


def render_page(src, name, site):
    """The finished HTML of one page."""
    header, body = split_header(read(os.path.join(src, "content", name + ".md")))
    values = {f"site.{k}": v for k, v in site.items()} | {"title": name} | header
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
    return text.rstrip("\n") + "\n"


def own_code():
    """Hash of gristmill's own source: a new version has to render everything."""
    here = os.path.dirname(os.path.abspath(__file__))
    names = sorted(n for n in os.listdir(here) if n.endswith(".py"))
    return hashlib.sha256("".join(f"{n}{digest(os.path.join(here, n))}" for n in names).encode()).hexdigest()


def record_path(out):
    """Beside the output folder: that one is published, and the site folder is wiped at each pull."""
    return os.path.abspath(out) + ".gristmill.json"


def load_record(out):
    try:
        with open(record_path(out), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"code": "", "pages": {}}


def render_noting(src, name, site):
    global USED
    USED = {}
    try:
        load_site(src)
        text = render_page(src, name, site)
        return text, {os.path.relpath(p, src): h for p, h in USED.items()}
    finally:
        USED = None


def build(src, out, full=False):
    record, site, code = load_record(out), load_site(src), own_code()
    old, new, done = record["pages"], {}, []
    names = pages(src)
    for name in names:
        target = os.path.join(out, name + ".html")
        if name not in old and os.path.exists(target):
            raise BuildError(f"{target} was not written by gristmill, it is left alone")
    for name in names:
        target = os.path.join(out, name + ".html")
        used = old.get(name)
        if not full and record["code"] == code and used is not None and os.path.exists(target):
            if all(digest(os.path.join(src, p)) == h for p, h in used.items()):
                new[name] = used
                continue
        text, new[name] = render_noting(src, name, site)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(text)
        done.append(name + ".html")
    for name in set(old) - set(new):
        target = os.path.join(out, name + ".html")
        if os.path.exists(target):
            os.remove(target)
    with open(record_path(out), "w", encoding="utf-8") as f:
        json.dump({"code": code, "pages": new}, f, indent=1, sort_keys=True)
    return done

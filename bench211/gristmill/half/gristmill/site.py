"""Finding the files of a site and turning pages into HTML."""
import json
import os
import re

from .markup import to_html

TAG = re.compile(r"\{\{\s*(include\s+)?([\w./-]+)\s*\}\}")


class BuildError(Exception):
    pass


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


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
    return json.loads(read(path)) if os.path.exists(path) else {}


def find_partial(src, name):
    """Text of an include. A page can be included as well, then without its header."""
    path = os.path.join(src, "partials", name + ".html")
    if os.path.exists(path):
        return read(path)
    path = os.path.join(src, "content", name + ".md")
    if os.path.exists(path):
        return to_html(split_header(read(path))[1])
    raise BuildError(f"nothing to include for {name}")


def default_layout(src):
    return "default" if os.path.exists(os.path.join(src, "partials", "layout-default.html")) else None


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


def build(src, out):
    site = load_site(src)
    done = []
    for name in pages(src):
        target = os.path.join(out, name + ".html")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(render_page(src, name, site))
        done.append(name + ".html")
    return done

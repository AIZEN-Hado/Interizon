# gristmill

Builds our small web site. Pages are Markdown files with a header, partials
are snippets of HTML, `site.json` holds values used on every page.

    python3 -m gristmill build site out

`{{title}}` is a value from the page header, `{{site.name}}` a value from
`site.json`, `{{include nav}}` pulls in a partial. `python3 -m unittest`
runs the tests. `tools/pull.py` is what the web host uses to fetch a new
version of the site.

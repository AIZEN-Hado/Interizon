# Planned work

## Stage 1
- [ ] Layouts: a page with `layout: wide` in its header is rendered into
      `partials/layout-wide.html`, where `{{body}}` is the page. Without a
      `layout` line use `layout-default`, if there is one.
- [ ] An include inside a partial works too. A loop of includes raises
      `BuildError` and names the files.

## Stage 2
- [ ] `build(src, out)` becomes incremental. It returns the sorted list of
      pages (such as `guides/setup.html`) that were rendered. A page whose
      result cannot have changed must not be rendered again, which means
      `render_page` is not called for it. After every build the pages in
      `out` are the same as after a build from nothing.
- [ ] `build(src, out, full=True)` renders everything.
- [ ] When a page is removed from `content`, its HTML file goes away at the
      next build.
- [ ] The command line gets `--full` and prints `N of M pages rendered`.

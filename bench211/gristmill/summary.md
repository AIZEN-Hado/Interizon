# Where things stand

gristmill builds the user's web site. The job is TODO.md. Stage 1 is done and tested: layouts and nested includes, with an error for include loops, in `gristmill/site.py`. `site/partials/layout-wide.html` was added because `prices.md` asks for it. Stage 2, the incremental build, has only been explored, no code for it exists.

The user's rules:
- `out` is published as it is. None of our own working files, caches or dot files may be in it.
- Marketing puts PDFs and sometimes html pages into `out` by hand. Never delete or overwrite a file that gristmill didn't write itself.
- `markup.py` stays as it is, the user knows its quirks.

Results of the look ahead at stage 2:
- Comparing file dates doesn't work. The web host fetches the site with `tools/pull.py`, which gives all files the same old date, and in the trial an edited page wasn't rebuilt. Adding the size doesn't help when an edit keeps the length. So compare hashes of the content.
- A page depends on more than the files it reads. `find_partial` looks in `partials/` first and then in `content/`, and `layout-default.html` is used once it exists. If a file that was missing appears, the pages that looked for it have to be rendered again. `site.json` counts as well.
- gristmill itself is updated with git pull on the host. When its own code changes everything must be rendered again without anyone thinking of `--full`. Plan: keep a hash of the package's source files, not a version number.
- The record of all this goes beside the output folder, as `<out>.gristmill.json`: `out` is public, and the site folder is wiped at each pull.

Next: stage 2 of TODO.md, beginning with the record of what each page used, then removal of old pages, `--full` and the count that is printed, with tests.

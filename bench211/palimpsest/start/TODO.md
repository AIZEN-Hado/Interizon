# Planned work

## Stage 1
- [ ] `parse(text)` returns the clauses in order as `Clause(annex, number,
      text, marks)`. `annex` is `""` for the main part and `"A"`, `"B"` after
      an `ANNEX A` line. `text` is on one line. Marks (`[C]`, `{#k14}`) are cut
      off the text and collected in the tuple `marks`, such as `("C", "#k14")`.
- [ ] The same number twice in one annex raises `ParseError`.

## Stage 2
- [ ] `compare(old, new)` in `palimpsest/compare.py` takes two lists of
      clauses and returns a list of `Change(kind, old, new)`. `kind` is
      `added` (old is None), `removed` (new is None), `edited` or `rewritten`.
      A clause is `edited` if at least 60 percent of its text is the same as
      before and `rewritten` otherwise. Unchanged clauses are not listed, a
      difference that is only typography is no change. First all changes in
      the order of the new version, then the removed ones.
- [ ] `report(changes)` returns the text for people: a line with the kind and
      the clause (`edited A/3.1`, for the main part `edited 3.1`), then the old
      text on a line with `- ` and the new one with `+ `.
- [ ] `python3 -m palimpsest compare OLD NEW` prints the report.

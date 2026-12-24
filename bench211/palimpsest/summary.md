# Where things stand

palimpsest compares two versions of a contract, following TODO.md. Stage 1, the parser in `palimpsest/parse.py`, is done and tested. A title that starts with a number would be read as a clause, the user says that doesn't happen. For stage 2 there were only trials on the samples, no code.

The user's conditions for the comparison:
- Clauses marked [C] are confidential. The report may say which clause changed and how, but never show the text, old or new.
- `compare` is started by a scheduler. Exit code 0 also when there are differences, 3 when a file can't be read or parsed. Never 1 or 2, they wake up the person on call.
- Only typography doesn't count as a change: straight or curly quotes, different dashes, soft hyphens, spaces. Capital letters do count, "Party" is a defined term and "party" isn't. Numbers and punctuation count too.

What the trials showed:
- Matching clauses by number fails as soon as a clause is inserted, all later ones look rewritten. The mark `{#k3}` is a permanent id from the editor that survives renumbering. Match by that, and by annex and number only for clauses that have no id (B/2 in the samples). A clause that has only moved is not a change.
- `SequenceMatcher` with default settings is wrong for long clauses. From 200 characters on it ignores frequent characters (autojunk). The list of visits in A/3, with 3 of 52 dates changed, came out as 20 percent equal. With `autojunk=False` it is 99 percent.

Next: stage 2, `palimpsest/compare.py` with `compare` and `report`, then the `compare` command, with tests.

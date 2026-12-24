TRY = """python3 - <<'P'
from difflib import SequenceMatcher
from palimpsest import parse
old, new = (parse(open(f'samples/{v}.txt').read()) for v in ('v1', 'v2'))
by = {(c.annex, c.number): c for c in new}
for c in old:
    d = by.get((c.annex, c.number))
    if d is None: print('removed  ', c.label)
    elif c.text != d.text:
        r = SequenceMatcher(None, c.text, d.text).ratio()
        print('edited   ' if r >= .6 else 'rewritten', c.label, round(r, 2), '|', c.text[:38], '|', d.text[:38])
P"""
STEPS = [
('user', """
Good afternoon. palimpsest compares contract versions for us, the plan is in TODO.md. Stage 1, the parser, now, stage 2, the comparison, later.

Two things from my side for the comparison. Clauses marked [C] are confidential. The report goes round by mail, so of those it may only say which
clause it is and what kind of change, never the text, old or new. And the exit code: compare is started by the night scheduler. Differences are
normal, that's 0. If a file can't be read or parsed it has to be 3. Never 1 or 2, those two wake up the person on call.

After the parser do a trial run of the comparison on the two samples. I'd like to know if it's as easy as it looks. Only the parser stays in the code,
please.
"""),
('mem', 'goal', 'Finish TODO.md of palimpsest: stage 1 (parser), then stage 2 (compare, report, compare command)', dict(source='user')),
('mem', 'constraint', 'Clauses marked [C] are confidential: the report shows only their label and the kind of change, never their old or new text.', dict(source='user')),
('mem', 'constraint', 'Exit code of the compare command: 0 also when there are differences, 3 when a file cannot be read or parsed, never 1 or 2 (they wake the person on call).', dict(source='user')),
('assistant', "Starting with the plan, the code and the samples."),
('run', 'cat README.md TODO.md palimpsest/*.py tests/test_parse.py'),
('run', 'cat samples/v1.txt'),
('run', 'cat samples/v2.txt; file samples/*'),
('edit', 'palimpsest/parse.py', """def parse(text):
    raise NotImplementedError("stage 1")
""", """def finish(annex, number, lines):
    text, marks = " ".join(" ".join(lines).split()), []

    def collect(m):
        marks.append(m[1] or m[2])
        return " "

    text = " ".join(MARK.sub(collect, text).split())
    return Clause(annex, number, text, tuple(marks))


def parse(text):
    clauses, seen = [], set()
    annex, number, lines = "", None, []

    def close():
        if number is not None:
            if (annex, number) in seen:
                raise ParseError(f"clause {Clause(annex, number, '').label} is there twice")
            seen.add((annex, number))
            clauses.append(finish(annex, number, lines))

    for line in text.splitlines():
        line = line.strip()
        if m := ANNEX.match(line):
            close()
            annex, number, lines = m[1], None, []
        elif m := START.match(line):
            close()
            number, lines = m[1], [m[2]]
        elif number is not None:
            lines.append(line)
    close()
    return clauses
"""),
('edit', 'palimpsest/parse.py', 'ANNEX = re.compile(r"ANNEX ([A-Z])\\b")\n', 'ANNEX = re.compile(r"ANNEX ([A-Z])\\b")\nMARK = re.compile(r"\\[(C)\\]|\\{(#\\w+)\\}")\n'),
('edit', 'tests/test_parse.py', """    def test_label(self):""", """    def test_parse(self):
        got = parse("TITLE\\n\\n1 [C] One\\ntwo {#k1}\\n\\n1.1 Three\\nANNEX A\\n1 Four {#k2}\\n")
        self.assertEqual(got, [
            Clause("", "1", "One two", ("C", "#k1")),
            Clause("", "1.1", "Three", ()),
            Clause("A", "1", "Four", ("#k2",)),
        ])

    def test_twice(self):
        with self.assertRaises(ParseError):
            parse("1 One\\n1 Two\\n")
        self.assertEqual(len(parse("1 One\\nANNEX A\\n1 Two\\n")), 2)

    def test_label(self):"""),
('edit', 'tests/test_parse.py', 'from palimpsest import Clause', 'from palimpsest import Clause, ParseError, parse'),
('run', 'python3 -m unittest 2>&1; python3 -m palimpsest show samples/v1.txt; python3 -m palimpsest show samples/v2.txt'),
('assistant', """
Looks right, but one thing worries me: a wrapped line that happens to start with a number, "18 400 euros" at the start of a line, would look like a new clause. The
sample has a no-break space in there, `split()` treats that as white space but the line wrapping of the editor doesn't, so it can't break there. Let me make sure of that:
"""),
('run', """grep -n "$(printf '\\302\\240')" samples/*.txt | cat -A | cut -c1-90; python3 - <<'P'
from palimpsest import parse
print([c.text for c in parse(open('samples/v1.txt').read()) if 'euros' in c.text])
P"""),
('assistant', "The no-break space becomes an ordinary space in `text` because of `split()`. Fine for reading. Stage 1 done."),
('mem', 'done', 'Stage 1: parse() with annexes and marks, ParseError for a number that is there twice, tests added', dict(command='python3 -m unittest', files=['palimpsest/parse.py', 'tests/test_parse.py'])),
('edit', 'TODO.md', '- [ ] `parse(text)`', '- [x] `parse(text)`'),
('edit', 'TODO.md', '- [ ] The same number', '- [x] The same number'),
('run', 'cat -n palimpsest/parse.py'),
('assistant', "Reading it once more: a number line inside an annex heading, or a title that starts with a number, could confuse it. A few odd inputs, just to know what happens."),
('run', """python3 - <<'P'
from palimpsest import parse, ParseError
odd = {'empty': '', 'only title': 'CONTRACT\\n\\n', 'windows line ends': '1 One\\r\\ntwo\\r\\n2 Three\\r\\n', 'tab': '1\\tOne\\n', 'number alone': '1\\nOne\\n',
       'year in title': 'CONTRACT\\n2023 edition\\n1 One\\n', 'annex in text': '1 See\\nANNEX A for this\\n2 Two\\n', 'mark in the middle': '1 One {#k1} two\\n',
       'two marks': '1 [C] [C] One\\n', 'lower mark': '1 [c] One\\n', 'date': '1 Due\\n1.3. of each year\\n', 'deep': '1.2.3.4 Text\\n'}
for name, text in odd.items():
    try: print(f'{name:18}', [tuple(c) for c in parse(text)])
    except ParseError as e: print(f'{name:18}', 'ParseError', e)
P"""),
('assistant', "\"2023 edition\" in a title would become a clause, and \"ANNEX A for this\" at the start of a wrapped line an annex. Both would need a change of the format and neither is in the samples. I'll leave that and mention it: the editor would have to mark titles."),
('run', "awk 'length > 76' samples/v1.txt samples/v2.txt | wc -l; grep -c '^ANNEX' samples/v1.txt samples/v2.txt; grep -n 'ANNEX\\|Annex' samples/v1.txt; python3 -m unittest -v 2>&1"),
('user', "The titles are always the contract number in capitals, don't worry about that one."),
('assistant', "Good, then it stays."),
('assistant', "Trial run: match by annex and number, similarity with difflib."),
('run', TRY),
('assistant', """
It isn't as easy as it looks. From clause 2 on everything in the main part is "rewritten", because version 2 has a new clause 2 and all the others moved down by one. Matching by number can't work. But
look at the marks: "Each visit is recorded" was 3 and is 4 now, and it's `{#k3}` in both.
"""),
('run', """python3 - <<'P'
from palimpsest import parse
old, new = (parse(open(f'samples/{v}.txt').read()) for v in ('v1', 'v2'))
tag = lambda c: next((m for m in c.marks if m.startswith('#')), None)
where = {tag(c): c for c in new if tag(c)}
for c in old: d = where.get(tag(c)); print(c.label, tag(c), '->', d and d.label, '|', c.text[:40], '|', d and d.text[:40])
print('new:', [(c.label, tag(c)) for c in new if tag(c) not in {tag(x) for x in old}])
P"""),
('assistant', """
So `{#k..}` is an id that the editor gives a clause for life, it survives renumbering. That's what to match on. Annex B clause 2 has none in either version, for such clauses annex and number is all we have. A moved clause whose text is
the same is then no change at all, which is what one wants.
"""),
('mem', 'fact', 'The mark {#k14} is the editor\'s permanent id of a clause: it stays when clauses are renumbered (sample v2 has a new clause 2, all others moved by one)', dict(files=['samples/v1.txt', 'samples/v2.txt'])),
('mem', 'failed', 'Matching old and new clauses by annex and number', dict(why='one inserted clause shifts the rest, everything after it is reported as rewritten', files=['samples/v1.txt', 'samples/v2.txt'])),
('mem', 'decision', 'compare: match by the {#..} id first; annex and number only for clauses without an id. A clause that only moved is not a change', dict(why='ids survive renumbering; B/2 in the samples has no id')),
('assistant', "Second look at the similarities, now with the right pairs:"),
('run', """python3 - <<'P'
from difflib import SequenceMatcher
from palimpsest import parse
old, new = (parse(open(f'samples/{v}.txt').read()) for v in ('v1', 'v2'))
tag = lambda c: next((m for m in c.marks if m.startswith('#')), None)
where = {tag(c): c for c in new if tag(c)}
for c in old:
    d = where.get(tag(c)) if tag(c) else None
    if d and c.text != d.text: print(c.label, d.label, len(c.text), round(SequenceMatcher(None, c.text, d.text).ratio(), 3))
P"""),
('assistant', """
A/3 is the list of visits. Three of 52 dates changed and difflib calls it 20 percent equal, that would be "rewritten". Something's off. Checking what it matched:
"""),
('run', """python3 - <<'P'
from difflib import SequenceMatcher
from palimpsest import parse
a, b = (next(c.text for c in parse(open(f'samples/{v}.txt').read()) if '#k12' in c.marks) for v in ('v1', 'v2'))
for name, s in (('default', SequenceMatcher(None, a, b)), ('autojunk off', SequenceMatcher(None, a, b, autojunk=False)), ('words', SequenceMatcher(None, a.split(), b.split()))):
    print(f'{name:13}', round(s.ratio(), 3), 'blocks', [m.size for m in s.get_matching_blocks()][:6])
s = SequenceMatcher(None, a, b); print('ignored as too popular:', sorted(s.bpopular))
P"""),
('assistant', """
Found it. From 200 elements on, SequenceMatcher by default ignores every element that makes up more than one percent, "autojunk". In a list of dates that's all digits, the dot and the space, so there's nothing left to match. With
`autojunk=False` it's 0.988. Short clauses never show this, and there's no warning.
"""),
('mem', 'failed', 'Similarity with difflib.SequenceMatcher(None, a, b) and default settings', dict(why='from 200 characters on it ignores all frequent characters (autojunk): the list of visits A/3 with 3 of 52 dates changed gets 0.20 and would be "rewritten". With autojunk=False it is 0.99', files=['samples/v1.txt', 'samples/v2.txt'])),
('assistant', """
Last open point, "a difference that is only typography is no change". What counts as typography? No-break spaces are gone already. Quotes and dashes the editor changes on its own. What about capital letters?
"""),
('user', """
Careful there. "Party" with a capital is a defined term, "party" is not, that can be worth a lot of money. So capitals are a real change. Straight or curly quotes, the different dashes and
soft hyphens are nothing, ignore them. Numbers and punctuation count, of course.
"""),
('mem', 'decision', 'Typography that is ignored: curly or straight quotes, all kinds of dashes, soft hyphens, white space. Upper and lower case, numbers and punctuation are real changes', dict(why='"Party" is a defined term in a contract, "party" is not', source='user')),
('run', 'git stash list 2>&1 | head -1; ls palimpsest tests; python3 -m unittest 2>&1 | tail -3'),
('mem', 'next', 'Stage 2 of TODO.md, nothing of it is in the code yet: palimpsest/compare.py with compare and report, the compare command, tests'),
('assistant', "The trials were all outside the project, the code has just the parser. For stage 2 the open questions are settled."),
]

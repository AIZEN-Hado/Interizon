STEPS = [
('user', """
Hei, stage 1 of TODO.md please, that's the reader. I'll want stage 2, the daily report, straight after.

Two things that matter more than nice code. The gateway has 64 MB of memory in total and the log for a year is a few hundred MB, so never
pull the file, or all readings of a sensor, into memory. And the report goes to the food inspection: if there were no
readings in an hour or a day the report has to say so, that means None in the data, not 0, not the last value, not something in between.
We had an "estimated" value in there once and got a formal letter.

When the reader is done have a look at what the daily report will need, especially the local time part, the gateway is a bit bare. Try it there
(tools/gateway_check.sh), I don't want to find out in the cellar. But don't leave drafts in the code.
"""),
('mem', 'goal', 'Finish TODO.md of pellworm: stage 1 (readings, latest), then stage 2 (daily report in local time, report command)', dict(source='user')),
('mem', 'constraint', 'The gateway has 64 MB and a year of log is hundreds of MB: never hold the file, or all readings of a sensor, in memory.', dict(source='user')),
('mem', 'constraint', 'An hour or a day without readings is None in the data: never 0, never the last value, never interpolated. The report goes to the food inspection.', dict(source='user')),
('assistant', "Understood. First the code and the data."),
('run', 'cat README.md TODO.md; ls -l */ | awk \'{print $5, $9}\'; cat tools/gateway_check.sh'),
('run', 'cat pellworm/log.py pellworm/__main__.py tests/test_log.py'),
('run', 'head -60 data/week.log; wc data/week.log; cut -d" " -f2 data/week.log | sort | uniq -c'),
('assistant', "A generator over the open file keeps memory flat. `boot` lines are not readings, the plan doesn't mention them but the README shows one, so they are skipped rather than an error."),
('edit', 'pellworm/log.py', """def readings(path, sensor=None):
    raise NotImplementedError("stage 1")


def latest(path):
    raise NotImplementedError("stage 1")
""", """def events(path, sensor=None):
    \"\"\"(time, sensor, text) for each line, 'boot' lines included.\"\"\"
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = LINE.match(line)
            if not m:
                raise LogError(f"line {n}: cannot read {line!r}")
            if sensor is None or m[7] == sensor:
                yield n, parse_time(*m.groups()[:6]), m[7], m[8]


def readings(path, sensor=None):
    for n, time, name, text in events(path, sensor):
        if text == "boot":
            continue
        try:
            yield Reading(time, name, float(text))
        except ValueError:
            raise LogError(f"line {n}: not a value: {text!r}") from None


def latest(path):
    last = {}
    for r in readings(path):
        last[r.sensor] = r
    return last
"""),
('edit', 'pellworm/log.py', """    \"\"\"(time, sensor, text) for each line, 'boot' lines included.\"\"\"""", """    \"\"\"(line number, time, sensor, text) for each line, 'boot' lines included.\"\"\""""),
('edit', 'tests/test_log.py', """    def test_parse_time(self):""", """    def test_readings(self):
        path = self.write("# log\\n\\n1970-01-01T00:00:10Z K1 4.5\\n1970-01-01T00:00:11Z K2 boot\\n1970-01-01T00:00:12Z K2 -18\\n")
        self.assertEqual(list(readings(path)), [Reading(10, "K1", 4.5), Reading(12, "K2", -18.0)])
        self.assertEqual([r.time for r in readings(path, "K2")], [12])

    def test_bad_lines(self):
        for bad in ("hello", "1970-01-01T00:00:10Z K1 warm"):
            with self.assertRaisesRegex(LogError, "line 2"):
                list(readings(self.write("# x\\n" + bad + "\\n")))

    def test_latest(self):
        path = self.write("1970-01-01T00:00:10Z K1 4.5\\n1970-01-01T00:00:20Z K1 4.6\\n")
        self.assertEqual(latest(path), {"K1": Reading(20, "K1", 4.6)})

    def test_parse_time(self):"""),
('edit', 'tests/test_log.py', 'from pellworm.log import parse_time', 'from pellworm import LogError, Reading, latest, readings\nfrom pellworm.log import parse_time'),
('run', 'python3 -m unittest 2>&1; tools/gateway_check.sh 2>&1 | tail -3; python3 -m pellworm latest data/week.log'),
('run', """python3 - <<'P'
import os, tracemalloc
from pellworm import readings
lines = open('data/week.log').read()
with open('/tmp/big.log', 'w') as f:
    for _ in range(300): f.write(lines)
print(os.path.getsize('/tmp/big.log') // 2**20, 'MB'); tracemalloc.start()
print(sum(1 for _ in readings('/tmp/big.log')), 'readings, peak', tracemalloc.get_traced_memory()[1] // 1024, 'KB'); os.remove('/tmp/big.log')
P"""),
('assistant', "Memory stays flat. Stage 1 done."),
('edit', 'TODO.md', '- [ ] `readings(path', '- [x] `readings(path'),
('edit', 'TODO.md', '- [ ] `latest(path)`', '- [x] `latest(path)`'),
('run', 'cat -n pellworm/log.py'),
('assistant', "What does the reader do with damaged lines? A gateway that loses power leaves half lines."),
('run', """python3 - <<'P'
from pellworm import readings, LogError
cases = {'half line': '2025-03-29T22:10:05Z K1 4.2\\n2025-03-29T22:1', 'no newline at end': '2025-03-29T22:10:05Z K1 4.2', 'windows': '2025-03-29T22:10:05Z K1 4.2\\r\\n', 'two spaces': '2025-03-29T22:10:05Z  K1 4.2\\n',
         'comma': '2025-03-29T22:10:05Z K1 4,2\\n', 'nan': '2025-03-29T22:10:05Z K1 nan\\n', 'month 13': '2025-13-29T22:10:05Z K1 4\\n', 'local time': '2025-03-29T22:10:05+01:00 K1 4\\n', 'zero bytes': '\\0\\0\\0\\0\\n'}
for name, text in cases.items():
    open('/tmp/pw.log', 'w').write(text)
    try: print(f'{name:18}', [tuple(r) for r in readings('/tmp/pw.log')])
    except Exception as e: print(f'{name:18}', type(e).__name__, e)
P
rm /tmp/pw.log"""),
('assistant', """
Mostly as planned, two gaps: month 13 comes out as a bare ValueError instead of a LogError with the line number, and "nan" is taken as a value. I'll close both. A question on half lines at the end after a power cut: an error there means
no report until someone edits the file. Is that what you want?
"""),
('user', "Yes, error is right. The logger writes a line in one go, if there's half a line something is really wrong and I want to see it."),
('assistant', "Then it stays strict."),
('edit', 'pellworm/log.py', """            if sensor is None or m[7] == sensor:
                yield n, parse_time(*m.groups()[:6]), m[7], m[8]
""", """            if sensor is None or m[7] == sensor:
                try:
                    time = parse_time(*m.groups()[:6])
                except ValueError as e:
                    raise LogError(f"line {n}: {e}") from None
                yield n, time, m[7], m[8]
"""),
('edit', 'pellworm/log.py', """        try:
            yield Reading(time, name, float(text))
        except ValueError:
            raise LogError(f"line {n}: not a value: {text!r}") from None
""", """        try:
            value = float(text)
        except ValueError:
            value = math.nan
        if not math.isfinite(value):
            raise LogError(f"line {n}: not a value: {text!r}")
        yield Reading(time, name, value)
"""),
('edit', 'pellworm/log.py', "import calendar\nimport re\n", "import calendar\nimport math\nimport re\n"),
('edit', 'tests/test_log.py', 'for bad in ("hello", "1970-01-01T00:00:10Z K1 warm"):', 'for bad in ("hello", "1970-01-01T00:00:10Z K1 warm", "1970-13-01T00:00:10Z K1 4", "1970-01-01T00:00:10Z K1 nan"):'),
('run', 'python3 -m unittest -v 2>&1; python3 -m pellworm latest nofile.log; echo "exit $?"; python3 -m pellworm; echo "exit $?"; for d in 25 26 27 28 29 30 31; do echo "03-$d $(grep -c "03-${d}T" data/week.log)"; done'),
('mem', 'done', 'Stage 1: readings() and latest() as generators over the file, boot lines skipped, tests added', dict(command='python3 -m unittest', files=['pellworm/log.py', 'tests/test_log.py'])),
('assistant', "For local time the standard library has `zoneinfo`. Trying it the gateway way:"),
('run', """cat > tests/test_tz_try.py <<'P'
import unittest
from datetime import datetime
class Try(unittest.TestCase):
    def test_zone(self):
        from zoneinfo import ZoneInfo
        self.assertEqual(datetime.fromtimestamp(1743292800, ZoneInfo('Europe/Stockholm')).hour, 1)
P
python3 -m unittest tests.test_tz_try 2>&1 | tail -3; echo ------ gateway; tools/gateway_check.sh tests.test_tz_try 2>&1 | tail -12"""),
('assistant', """
Good that you mentioned it. Here it passes, on the gateway `ZoneInfo('Europe/Stockholm')` raises ZoneInfoNotFoundError: the module is there but the
time zone data is not, and `tzdata` can't be installed. So stage 2 has to do the clock change itself. It's one rule for the EU: UTC+1, and UTC+2 from the
last Sunday in March 01:00 UTC to the last Sunday in October 01:00 UTC. Checking that rule against the real data on this machine:
"""),
('mem', 'failed', 'Local time with zoneinfo.ZoneInfo("Europe/Stockholm")', dict(why='works on a normal machine, raises ZoneInfoNotFoundError on the gateway: there is no time zone data and tzdata cannot be installed. Seen with tools/gateway_check.sh', files=['tools/gateway_check.sh'])),
('run', """rm tests/test_tz_try.py; python3 - <<'P'
import calendar
from datetime import datetime
from zoneinfo import ZoneInfo
def change(year, month):
    last = max(w[6] for w in calendar.monthcalendar(year, month)); return calendar.timegm((year, month, last, 1, 0, 0))
def offset(t):
    y = datetime.utcfromtimestamp(t).year; return 7200 if change(y, 3) <= t < change(y, 10) else 3600
z = ZoneInfo('Europe/Stockholm'); bad = 0
for t in range(calendar.timegm((2000, 1, 1, 0, 0, 0)), calendar.timegm((2037, 1, 1, 0, 0, 0)), 1800):
    bad += offset(t) != datetime.fromtimestamp(t, z).utcoffset().total_seconds()
print('wrong:', bad)
P"""),
('mem', 'decision', 'Own function for the UTC offset: 3600, and 7200 from the last Sunday of March 01:00 UTC to the last Sunday of October 01:00 UTC', dict(why='no time zone data on the gateway; compared with zoneinfo for every half hour of 2000 to 2036, no difference')),
('assistant', "No difference in 37 years. Then a rough daily table, to see whether the numbers look sane."),
('run', """python3 - <<'P'
import collections, time
from pellworm import readings
d = collections.defaultdict(list)
for r in readings('data/week.log'): d[r.sensor, time.strftime('%m-%d', time.gmtime(r.time))].append(r.value)
for k, v in sorted(d.items()): print(*k, 'n', len(v), 'low', min(v), 'high', max(v), 'mean', round(sum(v) / len(v), 2))
P
grep -n -B1 -A2 '85.0' data/week.log"""),
('assistant', """
A cold room at 85 degrees twice in a week, both times two seconds after a `boot` line, and normal again a minute later. That's not a temperature, 85.0 is
what this type of sensor reports after power-on until it has measured for the first time. `daily` has to drop an 85.0 that directly follows a boot of the same
sensor. Only there, a real 85 elsewhere should stay visible. `events()` still delivers the boot lines, that helps.
"""),
('mem', 'fact', 'An 85.0 directly after a "boot" line of the same sensor is the power-on value, not a temperature: daily() must drop it (only there, not every 85.0)', dict(files=['data/week.log', 'pellworm/log.py'], why='seen twice in data/week.log, two seconds after boot; events() still delivers the boot lines')),
('run', "grep K1 data/week.log | cut -c1-13 | sort | uniq -c | sort -rn | head -8"),
('assistant', """
Another point about the mean. K1 sends 1 to 4 readings in a normal hour and up to 26 when the door is open, it sends more often when the value moves. The plain mean of a
day is then mostly a mean of the open door. Do you want that?
"""),
('user', """
no, every hour should count the same. so the mean of a day is the mean of the hours that have readings. low and high are from the single
readings of course.
"""),
('mem', 'decision', 'The mean of a day is the mean of its hourly means (hours that have readings), not of all readings; low and high come from the single readings', dict(why='the sensors send more often while the value changes, so an open door would dominate', source='user')),
('assistant', "I'll take the unrounded hourly means for that and round only at the end."),
('run', 'ls tests pellworm; tools/gateway_check.sh 2>&1 | tail -3'),
('mem', 'next', 'Stage 2 of TODO.md, nothing of it is in the code yet: pellworm/daily.py, the report command, tests; then run tools/gateway_check.sh'),
('assistant', "Stage 1 is complete, the trial test is removed, the offset rule above goes into `daily.py` when I start on stage 2."),
]

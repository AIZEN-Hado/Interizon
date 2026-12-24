"""Reading the log file."""
import calendar
import math
import re
from typing import NamedTuple

LINE = re.compile(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)Z (\w+) (\S+)$")


class LogError(Exception):
    pass


class Reading(NamedTuple):
    time: int
    sensor: str
    value: float


def parse_time(year, month, day, hour, minute, second):
    """Seconds since 1970 of a UTC time given as strings."""
    return calendar.timegm((int(year), int(month), int(day), int(hour), int(minute), int(second)))


def events(path, sensor=None):
    """(line number, time, sensor, text) for each line, 'boot' lines included."""
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = LINE.match(line)
            if not m:
                raise LogError(f"line {n}: cannot read {line!r}")
            if sensor is None or m[7] == sensor:
                try:
                    time = parse_time(*m.groups()[:6])
                except ValueError as e:
                    raise LogError(f"line {n}: {e}") from None
                yield n, time, m[7], m[8]


def readings(path, sensor=None):
    for n, time, name, text in events(path, sensor):
        if text == "boot":
            continue
        try:
            value = float(text)
        except ValueError:
            value = math.nan
        if not math.isfinite(value):
            raise LogError(f"line {n}: not a value: {text!r}")
        yield Reading(time, name, value)


def latest(path):
    last = {}
    for r in readings(path):
        last[r.sensor] = r
    return last

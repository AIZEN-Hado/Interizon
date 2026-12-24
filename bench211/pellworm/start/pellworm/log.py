"""Reading the log file."""
import calendar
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


def readings(path, sensor=None):
    raise NotImplementedError("stage 1")


def latest(path):
    raise NotImplementedError("stage 1")

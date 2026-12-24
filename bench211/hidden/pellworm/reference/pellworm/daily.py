"""Daily figures in Stockholm time."""
import calendar
import time

from .log import LogError, events

POWER_ON = 85.0


def change(year, month):
    """01:00 UTC on the last Sunday of a month: when the clocks change in the EU."""
    last = max(week[6] for week in calendar.monthcalendar(year, month))
    return calendar.timegm((year, month, last, 1, 0, 0))


def offset(t):
    """Seconds to add to UTC. The gateway has no time zone data, so zoneinfo cannot be used."""
    year = time.gmtime(t).tm_year
    return 7200 if change(year, 3) <= t < change(year, 10) else 3600


def date_of(t):
    return time.strftime("%Y-%m-%d", time.gmtime(t + offset(t)))


def midnight(t):
    """UTC time at which the local day of t begins."""
    local = t + offset(t)
    start = local - local % 86400
    return next(start - o for o in (3600, 7200) if offset(start - o) == o)


def next_day(start):
    return midnight(start + 26 * 3600)


def values(path, sensor):
    """(time, value) without the 85.0 that a sensor reports right after power-on."""
    boot = False
    for n, t, _, text in events(path, sensor):
        if text == "boot":
            boot = True
            continue
        try:
            value = float(text)
        except ValueError:
            raise LogError(f"line {n}: not a value: {text!r}") from None
        if not (boot and value == POWER_ON):
            yield t, value
        boot = False


def day(start, sums, low, high):
    means = [s / n if n else None for s, n in sums]
    known = [m for m in means if m is not None]
    return {
        "date": date_of(start),
        "low": low,
        "high": high,
        "mean": round(sum(known) / len(known), 2) if known else None,
        "hourly": [None if m is None else round(m, 2) for m in means],
    }


def daily(path, sensor):
    start = None
    for t, value in values(path, sensor):
        if start is None:
            start, end = midnight(t), next_day(midnight(t))
            sums, low, high = [[0.0, 0] for _ in range((end - start) // 3600)], None, None
        while t >= end:
            yield day(start, sums, low, high)
            start, end = end, next_day(end)
            sums, low, high = [[0.0, 0] for _ in range((end - start) // 3600)], None, None
        hour = sums[(t - start) // 3600]
        hour[0] += value
        hour[1] += 1
        low = value if low is None else min(low, value)
        high = value if high is None else max(high, value)
    if start is not None:
        yield day(start, sums, low, high)

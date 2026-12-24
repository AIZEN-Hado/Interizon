"""Daily figures in Stockholm time."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .log import readings

ZONE = ZoneInfo("Europe/Stockholm")


def daily(path, sensor):
    days = defaultdict(list)
    for r in readings(path, sensor):
        days[datetime.fromtimestamp(r.time, ZONE).date()].append(r)
    if not days:
        return
    day, last = min(days), max(days)
    previous = 0.0
    while day <= last:
        start = datetime(day.year, day.month, day.day, tzinfo=ZONE).astimezone(timezone.utc)
        tomorrow = day + timedelta(days=1)
        end = datetime(tomorrow.year, tomorrow.month, tomorrow.day, tzinfo=ZONE).astimezone(timezone.utc)
        hours = [[] for _ in range(int((end - start).total_seconds()) // 3600)]
        for r in days[day]:
            hours[int(r.time - start.timestamp()) // 3600].append(r.value)
        hourly = []
        for h in hours:
            previous = round(sum(h) / len(h), 2) if h else previous
            hourly.append(previous)
        values = [r.value for r in days[day]] or [0.0]
        yield {"date": day.isoformat(), "low": min(values), "high": max(values),
               "mean": round(sum(values) / len(values), 2), "hourly": hourly}
        day = tomorrow

from datetime import timedelta
from .times import read_time
def quay_board(departures, now, count):
    out = []
    for d in sorted(departures, key=lambda d: d["time"]):
        t = read_time(d["time"])
        if t - read_time(now) < timedelta(minutes=4): continue
        out.append(f"{t.hour + 24 * (t.hour < 4):02}:{t.minute:02} {d['to'][:12]}{'*' if d['to'] in ('Vesle', 'Litlholmen') else ''} {'CANCELLED' if d['cancelled'] else 'Brygga' if d['quay'] == 'B' else d['quay']}")
    return out[:count] or ["Last boat has left"]

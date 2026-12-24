from .times import read_day
def litres_used(readings, vessel):
    out = []; rows = [r for r in readings if r["meter"] != 0]
    for a, b in zip(rows, rows[1:]):
        days = (read_day(b["day"]) - read_day(a["day"])).days
        x = (b["meter"] - a["meter"]) % 100000 * (10 if vessel == "Ternen" else 1) * (1 - .00084 * (b["temp"] - 15))
        out.append(None if days > 3 or x > 9000 * max(1, days) else round(x, 1))
    return out

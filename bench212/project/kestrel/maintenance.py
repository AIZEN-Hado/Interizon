"""The maintenance part."""


def open_items(rows):
    return [r for r in rows if not r.get("closed")]


def find(rows, number):
    for r in rows:
        if r["number"] == number:
            return r
    return None


def per_day(rows):
    out = {}
    for r in rows:
        out.setdefault(r["day"], []).append(r)
    return out

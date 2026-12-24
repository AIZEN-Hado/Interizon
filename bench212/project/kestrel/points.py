"""Points for regular customers."""


def balance(entries):
    return sum(e["points"] for e in entries)


def level(points):
    return "gold" if points >= 5000 else "blue"

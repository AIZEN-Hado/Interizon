"""Fuel meters."""


def in_order(readings):
    return sorted(readings, key=lambda r: r["day"])


def last_reading(readings):
    return in_order(readings)[-1] if readings else None

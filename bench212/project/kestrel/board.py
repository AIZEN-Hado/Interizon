"""Departures."""


def from_quay(departures, quay):
    return [d for d in departures if d["quay"] == quay]


def in_order(departures):
    return sorted(departures, key=lambda d: d["time"])

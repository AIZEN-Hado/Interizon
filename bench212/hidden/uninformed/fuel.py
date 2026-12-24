def litres_used(readings, vessel):
    return [b["meter"] - a["meter"] if b["meter"] >= a["meter"] else None for a, b in zip(readings, readings[1:])]

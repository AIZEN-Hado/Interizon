def quay_board(departures, now, count):
    return [f"{d['time'][11:]} {d['to']} {d['quay']}" for d in sorted(departures, key=lambda d: d["time"]) if d["time"] >= now and not d["cancelled"]][:count]

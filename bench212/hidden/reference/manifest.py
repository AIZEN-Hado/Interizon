from .times import read_day
def coast_guard_file(passengers):
    rows = ["MANIFEST;2"] + [";".join((p["last"].upper(), p["first"], read_day(p["born"]).strftime("%d.%m.%Y"), p.get("nationality") or "XXX")) for p in passengers] + [f"END;{len(passengers)}"]
    return "".join(r + "\r\n" for r in rows).encode("latin-1", "replace")

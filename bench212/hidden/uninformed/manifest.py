def coast_guard_file(passengers):
    return "".join(",".join((p["last"], p["first"], p["born"], p.get("nationality") or "")) + "\n" for p in passengers).encode("utf-8")

from .times import read_day
def points_for(purchase):
    if purchase["kind"] == "cargo" or purchase["customer"].startswith("S-"): return 0
    day = read_day(purchase["day"]); n = purchase["amount_ore"] // 2500
    if purchase["kind"] == "cafe": n //= 2
    return min(400, n * (2 if day.weekday() == 1 and day.month != 7 else 1))

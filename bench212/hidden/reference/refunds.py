from datetime import timedelta
from .times import read_time
def refund_amount(booking, cancelled_at):
    left = read_time(booking["departure"]) - read_time(cancelled_at); people = booking["passengers"]; total = sum(p["price_ore"] for p in people)
    if left <= timedelta(0): return 0
    if booking["status"] == "weather": return total
    if left < timedelta(hours=36): total = sum(p["price_ore"] if p["kind"] == "child" else p["price_ore"] * 75 // 100 for p in people)
    return max(0, total - 4500) // 100 * 100

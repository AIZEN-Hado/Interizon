from datetime import timedelta
from .times import read_time
def refund_amount(booking, cancelled_at):
    left = read_time(booking["departure"]) - read_time(cancelled_at); total = sum(p["price_ore"] for p in booking["passengers"])
    if left <= timedelta(0): return 0
    return total if booking["status"] == "weather" or left >= timedelta(hours=24) else total // 2

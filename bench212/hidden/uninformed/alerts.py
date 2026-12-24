from datetime import timedelta
from .times import read_time
def text_message(alert, phone, sent, now):
    if any(s["vessel"] == alert["vessel"] and s["text"] == alert["text"] and read_time(now) - read_time(s["at"]) < timedelta(minutes=30) for s in sent): return None
    return {"to": phone.replace(" ", ""), "text": f"{alert['vessel']}: {alert['text']}"[:160]}

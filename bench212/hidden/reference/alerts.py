from datetime import timedelta
from .times import read_time
def text_message(alert, phone, sent, now):
    t = read_time(now); clock = t.strftime("%H:%M")
    if alert["severity"] < 4 and (clock >= "22:30" or clock < "05:30"): return None
    if any(s["vessel"] == alert["vessel"] and s["text"] == alert["text"] and t - read_time(s["at"]) < timedelta(minutes=45) for s in sent): return None
    text = f"[{alert['vessel']}] {alert['text']}"
    for a, b in (("\u00e6", "ae"), ("\u00f8", "oe"), ("\u00e5", "aa"), ("\u00c6", "AE"), ("\u00d8", "OE"), ("\u00c5", "AA")): text = text.replace(a, b)
    return {"to": "".join(phone.split()).replace("+", "00"), "text": (text.upper() if alert["severity"] == 5 else text)[:134]}

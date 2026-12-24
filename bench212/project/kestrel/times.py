from datetime import datetime

from .errors import KestrelError


def read_time(text):
    """'2025-06-01T10:00' as a datetime."""
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M")
    except (TypeError, ValueError):
        raise KestrelError(f"not a time: {text!r}") from None


def read_day(text):
    """'2025-06-01' as a date."""
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise KestrelError(f"not a day: {text!r}") from None

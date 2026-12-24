"""Cancelled bookings."""


def fare(booking):
    """What the whole booking cost, in øre."""
    return sum(p["price_ore"] for p in booking["passengers"])


def is_cancelled(booking):
    return booking.get("cancelled_at") is not None

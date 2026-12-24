"""Reading and writing amounts. Everything is a Decimal, never a float."""
from decimal import Decimal, InvalidOperation

CENT = Decimal("0.01")


def number(value):
    """A Decimal from what is in the book: '12.50', 3, or '1,5' from old entries."""
    if isinstance(value, bool) or value is None:
        raise ValueError(f"not a number: {value!r}")
    try:
        n = Decimal(str(value).strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"not a number: {value!r}") from None
    if not n.is_finite():
        raise ValueError(f"not a number: {value!r}")
    return n


def show(amount):
    """'1234.50', for people and for files."""
    return f"{amount.quantize(CENT):f}"

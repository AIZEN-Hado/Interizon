"""Sums of an invoice and of the book."""
from decimal import Decimal

from .money import CENT, number


def totals(invoice):
    net = vat = Decimal("0.00")
    for line in invoice["lines"]:
        amount = (number(line["qty"]) * number(line["price"])).quantize(CENT)
        net += amount
        vat += (amount * number(line["rate"]) / 100).quantize(CENT)
    return {"net": net, "vat": vat, "total": net + vat}


def vat_summary(book):
    base = {}
    for invoice in book.invoices:
        if invoice.get("void"):
            continue
        for line in invoice["lines"]:
            rate = number(line["rate"])
            base[rate] = base.get(rate, 0) + number(line["qty"]) * number(line["price"])
    return {str(r): (base[r] * r / 100).quantize(CENT) for r in sorted(base)}

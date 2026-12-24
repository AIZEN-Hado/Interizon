"""Sums of an invoice and of the book."""
from decimal import ROUND_HALF_UP, Decimal

from .money import CENT, number


def cents(amount):
    return amount.quantize(CENT, ROUND_HALF_UP)


def by_rate(invoice):
    """{rate: (net, vat)}. Lines of one rate are added up first and rounded once, half up,
    like the accountant does. Webshop prices include the VAT. A void invoice counts as zero."""
    sums = {}
    for line in invoice["lines"]:
        rate = number(line["rate"])
        sums[rate] = sums.get(rate, Decimal(0)) + number(line["qty"]) * number(line["price"])
    out = {}
    for rate, amount in sums.items():
        amount = Decimal("0.00") if invoice.get("void") else cents(amount)
        if invoice.get("source") == "webshop":
            vat = cents(amount * rate / (100 + rate))
            out[rate] = (amount - vat, vat)
        else:
            out[rate] = (amount, cents(amount * rate / 100))
    return out


def totals(invoice):
    parts = by_rate(invoice).values()
    net, vat = sum((n for n, _ in parts), Decimal("0.00")), sum((v for _, v in parts), Decimal("0.00"))
    return {"net": net, "vat": vat, "total": net + vat}


def vat_summary(book):
    """Adds up what is printed on the invoices, the tax form is checked against them."""
    out = {}
    for invoice in book.invoices:
        if not invoice.get("void"):
            for rate, (_, vat) in by_rate(invoice).items():
                out[rate] = out.get(rate, Decimal("0.00")) + vat
    return {f"{rate.normalize():f}": out[rate] for rate in sorted(out)}

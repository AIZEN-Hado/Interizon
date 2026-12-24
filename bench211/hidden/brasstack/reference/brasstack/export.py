"""The export for the accountant."""
import csv

from .money import show
from .totals import totals

COLUMNS = ("number", "date", "customer", "net", "vat", "total")


def export_csv(book, file):
    out = csv.writer(file)
    out.writerow(COLUMNS)
    for i in sorted(book.invoices, key=lambda i: i["number"]):
        t = totals(i)
        out.writerow([i["number"], i["date"], i["customer"], show(t["net"]), show(t["vat"]), show(t["total"])])

"""The book: a JSON file with all invoices and the next free number."""
import copy
import json
import os
import tempfile

from .money import number as to_number


class BookError(Exception):
    pass


class Book:
    def __init__(self, path):
        self.path = path
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {"next": 1, "invoices": []}
        self.next = data["next"]
        self.invoices = data["invoices"]

    def save(self):
        folder = os.path.dirname(os.path.abspath(self.path))
        fd, name = tempfile.mkstemp(dir=folder, prefix=".book")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"next": self.next, "invoices": self.invoices}, f, indent=1, ensure_ascii=False)
            f.write("\n")
        os.replace(name, self.path)

    def add(self, invoice):
        """Check an invoice, put it in the book, return its number."""
        for field in ("date", "customer"):
            if not invoice.get(field):
                raise BookError(f"an invoice needs a {field}")
        lines = invoice.get("lines")
        if not lines:
            raise BookError("an invoice needs at least one line")
        for n, line in enumerate(lines, 1):
            for field in ("qty", "price", "rate"):
                try:
                    to_number(line.get(field))
                except ValueError as e:
                    raise BookError(f"line {n}, {field}: {e}") from None
        entry = {**copy.deepcopy(invoice), "number": self.next}
        entry.setdefault("source", "manual")
        entry.pop("void", None)
        self.invoices.append(entry)
        self.next += 1
        return entry["number"]

    def credit(self, number, date):
        """Add a credit note for an invoice and return its number."""
        old = self.get(number)
        note = {k: copy.deepcopy(old[k]) for k in ("customer", "source", "lines")}
        for line in note["lines"]:
            line["qty"] = str(-to_number(line["qty"]))
        note.update(date=date, credits=number)
        note["number"] = f"C-{1 + sum('credits' in i for i in self.invoices)}"
        old["credited_by"] = note["number"]
        self.invoices.append(note)
        return note["number"]

    def void(self, number):
        invoice = self.get(number)
        if invoice.get("void"):
            raise BookError(f"invoice {number} is void already")
        invoice["void"] = True

    def get(self, number):
        for invoice in self.invoices:
            if invoice["number"] == number:
                return invoice
        raise BookError(f"no invoice {number}")

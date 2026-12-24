"""The book: a JSON file with all invoices and the next free number."""
import json
import os
import tempfile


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

    def get(self, number):
        for invoice in self.invoices:
            if invoice["number"] == number:
                return invoice
        raise BookError(f"no invoice {number}")

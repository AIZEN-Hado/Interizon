import argparse
import json
import sys

from .book import Book, BookError
from .export import export_csv
from .money import show
from .totals import vat_summary


def build_parser():
    p = argparse.ArgumentParser(prog="brasstack")
    p.add_argument("--book", default="book.json")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    add = sub.add_parser("add")
    add.add_argument("file")
    void = sub.add_parser("void")
    void.add_argument("number", type=int)
    sub.add_parser("summary")
    credit = sub.add_parser("credit")
    credit.add_argument("number", type=int)
    credit.add_argument("date")
    sub.add_parser("export")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        book = Book(args.book)
        if args.command == "list":
            for i in book.invoices:
                mark = " void" if i.get("void") else ""
                print(f"{i['number']} {i['date']} {i['customer']}{mark}")
        elif args.command == "add":
            with open(args.file, encoding="utf-8") as f:
                print(book.add(json.load(f)))
            book.save()
        elif args.command == "void":
            book.void(args.number)
            book.save()
        elif args.command == "summary":
            for rate, amount in vat_summary(book).items():
                print(rate, show(amount))
        elif args.command == "credit":
            print(book.credit(args.number, args.date))
            book.save()
        elif args.command == "export":
            export_csv(book, sys.stdout)
        return 0
    except (BookError, OSError, json.JSONDecodeError) as e:
        print(f"brasstack: {e}", file=sys.stderr)
        return 1

import argparse
import json
import sys

from .book import Book, BookError


def build_parser():
    p = argparse.ArgumentParser(prog="brasstack")
    p.add_argument("--book", default="book.json")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    add = sub.add_parser("add")
    add.add_argument("file")
    void = sub.add_parser("void")
    void.add_argument("number", type=int)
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
        return 0
    except (BookError, OSError, json.JSONDecodeError) as e:
        print(f"brasstack: {e}", file=sys.stderr)
        return 1

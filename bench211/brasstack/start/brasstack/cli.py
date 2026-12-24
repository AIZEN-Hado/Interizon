import argparse
import sys

from .book import Book, BookError


def build_parser():
    p = argparse.ArgumentParser(prog="brasstack")
    p.add_argument("--book", default="book.json")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        book = Book(args.book)
        if args.command == "list":
            for i in book.invoices:
                mark = " void" if i.get("void") else ""
                print(f"{i['number']} {i['date']} {i['customer']}{mark}")
        return 0
    except BookError as e:
        print(f"brasstack: {e}", file=sys.stderr)
        return 1

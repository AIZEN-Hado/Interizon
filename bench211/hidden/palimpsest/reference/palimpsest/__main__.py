import argparse
import sys

from .compare import compare, report
from .parse import ParseError, parse


def load(path):
    with open(path, encoding="utf-8") as f:
        return parse(f.read())


def main(argv=None):
    p = argparse.ArgumentParser(prog="palimpsest")
    sub = p.add_subparsers(dest="command", required=True)
    show = sub.add_parser("show")
    show.add_argument("file")
    comp = sub.add_parser("compare")
    comp.add_argument("old")
    comp.add_argument("new")
    args = p.parse_args(argv)
    if args.command == "show":
        for clause in load(args.file):
            print(f"{clause.label:8} {clause.text[:60]}")
    elif args.command == "compare":
        try:
            old, new = load(args.old), load(args.new)
        except (OSError, UnicodeError, ParseError) as e:
            print(f"palimpsest: {e}", file=sys.stderr)
            return 3  # 1 and 2 would wake the person on call
        print(report(compare(old, new)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

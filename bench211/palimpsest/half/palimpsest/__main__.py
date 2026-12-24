import argparse
import sys

from .parse import parse


def load(path):
    with open(path, encoding="utf-8") as f:
        return parse(f.read())


def main(argv=None):
    p = argparse.ArgumentParser(prog="palimpsest")
    sub = p.add_subparsers(dest="command", required=True)
    show = sub.add_parser("show")
    show.add_argument("file")
    args = p.parse_args(argv)
    if args.command == "show":
        for clause in load(args.file):
            print(f"{clause.label:8} {clause.text[:60]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

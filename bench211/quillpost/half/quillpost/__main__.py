import argparse
import sys

from .archive import load


def main(argv=None):
    p = argparse.ArgumentParser(prog="quillpost")
    sub = p.add_subparsers(dest="command", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("file")
    args = p.parse_args(argv)
    if args.command == "list":
        for n, mail in enumerate(load(args.file), 1):
            print(n, mail.sent, mail.name or mail.address, "|", mail.subject)
    return 0


if __name__ == "__main__":
    sys.exit(main())

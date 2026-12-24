import argparse
import sys

from .archive import load
from .digest import digest


def main(argv=None):
    p = argparse.ArgumentParser(prog="quillpost")
    sub = p.add_subparsers(dest="command", required=True)
    ls = sub.add_parser("list")
    ls.add_argument("file")
    slip = sub.add_parser("digest")
    slip.add_argument("file")
    slip.add_argument("day")
    args = p.parse_args(argv)
    if args.command == "list":
        for n, mail in enumerate(load(args.file), 1):
            print(n, mail.sent, mail.name or mail.address, "|", mail.subject)
    elif args.command == "digest":
        print(digest(args.file, args.day))
    return 0


if __name__ == "__main__":
    sys.exit(main())

import argparse
import sys

from .site import BuildError, build
from .site import pages as all_pages


def main(argv=None):
    p = argparse.ArgumentParser(prog="gristmill")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("src")
    b.add_argument("out")
    b.add_argument("--full", action="store_true", help="render every page")
    args = p.parse_args(argv)
    try:
        pages = build(args.src, args.out, full=args.full)
    except BuildError as e:
        print(f"gristmill: {e}", file=sys.stderr)
        return 1
    print(f"{len(pages)} of {len(all_pages(args.src))} pages rendered")
    return 0


if __name__ == "__main__":
    sys.exit(main())

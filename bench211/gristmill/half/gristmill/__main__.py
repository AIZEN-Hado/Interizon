import argparse
import sys

from .site import BuildError, build


def main(argv=None):
    p = argparse.ArgumentParser(prog="gristmill")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("src")
    b.add_argument("out")
    args = p.parse_args(argv)
    try:
        pages = build(args.src, args.out)
    except BuildError as e:
        print(f"gristmill: {e}", file=sys.stderr)
        return 1
    print(f"{len(pages)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())

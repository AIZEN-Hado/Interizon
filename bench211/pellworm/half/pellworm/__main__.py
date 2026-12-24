import argparse
import sys
import time

from .log import LogError, latest


def main(argv=None):
    p = argparse.ArgumentParser(prog="pellworm")
    sub = p.add_subparsers(dest="command", required=True)
    last = sub.add_parser("latest")
    last.add_argument("file")
    args = p.parse_args(argv)
    try:
        if args.command == "latest":
            for name, r in sorted(latest(args.file).items()):
                print(name, time.strftime("%Y-%m-%d %H:%M:%SZ", time.gmtime(r.time)), r.value)
        return 0
    except (LogError, OSError) as e:
        print(f"pellworm: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

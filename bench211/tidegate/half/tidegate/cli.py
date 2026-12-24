import argparse
import json
import sys
import time

from .queue import Queue, UnknownJob


def build_parser():
    p = argparse.ArgumentParser(prog="tidegate")
    p.add_argument("--db", default="queue.sqlite")
    sub = p.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    add.add_argument("kind")
    add.add_argument("payload", type=json.loads)
    add.add_argument("--priority", type=int, default=0)
    ls = sub.add_parser("list")
    ls.add_argument("--state")
    log = sub.add_parser("log")
    log.add_argument("id")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    queue = Queue(args.db)
    try:
        if args.command == "add":
            print(queue.add(args.kind, args.payload, time.time(), args.priority))
        elif args.command == "list":
            for job in queue.list(args.state):
                print(job["id"], job["state"], job["priority"], job["kind"])
        elif args.command == "log":
            for a in queue.attempts(args.id):
                print(a["n"], a["started"], a["ended"] or "-", a["error"] or "-")
        return 0
    except UnknownJob as e:
        print(f"unknown job {e.args[0]}", file=sys.stderr)
        return 1
    finally:
        queue.close()

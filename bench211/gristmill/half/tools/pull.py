"""python3 tools/pull.py FROM TO

Copies a checked out site to the web host's working folder. All files get the
same date, so that two hosts with the same version have identical folders."""
import os
import shutil
import sys

STAMP = 1_700_000_000


def pull(src, dst):
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst)
    for at, dirs, names in os.walk(dst):
        for n in names:
            os.utime(os.path.join(at, n), (STAMP, STAMP))


if __name__ == "__main__":
    pull(*sys.argv[1:3])

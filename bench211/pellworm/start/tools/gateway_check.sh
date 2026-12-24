#!/bin/sh
# Runs the tests like on the gateway: no site packages, no system data for Python.
cd "$(dirname "$0")/.." && PYTHONTZPATH=/nonexistent exec python3 -S -m unittest "$@"

# pellworm

Reads the temperature log of our cold rooms. It runs on a small gateway in
the cellar, Python 3.11 and nothing else installed.

A line of the log is a time in UTC, a sensor and a value, in time order:

    2025-03-29T22:10:05Z K1 4.2
    2025-03-29T22:14:41Z K2 boot

    python3 -m pellworm latest data/week.log

`tools/gateway_check.sh` runs the tests the way they run on the gateway.

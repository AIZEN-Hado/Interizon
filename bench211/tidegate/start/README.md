# tidegate

A small job queue on one SQLite file. Two dispatch hosts share the file over
the network and run whatever is due.

    python3 -m tidegate --db queue.sqlite add label-print '{"tray": 4}'
    python3 -m tidegate --db queue.sqlite list
    python3 -m tidegate --db queue.sqlite log 1f0c

`data/sample.sql` is a dump of a real queue from last spring.
Run the tests with `python3 -m unittest`.

# quillpost

Prints a slip with the day's customer mail for the front desk. The mail
server appends every mail that comes in to one mbox file, the archive.

    python3 -m quillpost list data/archive.mbox

`data/archive.mbox` is a copy of a few days in May with invented names.
`python3 -m unittest` runs the tests.

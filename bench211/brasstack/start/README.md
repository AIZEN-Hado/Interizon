# brasstack

Invoices for the workshop. All invoices are in one JSON file, the book.

    python3 -m brasstack --book book.json add new.json
    python3 -m brasstack --book book.json list
    python3 -m brasstack --book book.json void 1043

`samples/march.json` is our real book for March (customers changed),
`samples/accountant.csv` is what the accountant's program says about the same
invoices. `python3 -m unittest` runs the tests.

# palimpsest

Compares two versions of a contract, clause by clause. The input is the text
export of the legal department's editor:

    1.2 [C] The price is reviewed once a year. {#k14}

A clause starts with its number and goes on until the next number or the next
`ANNEX` line. Whatever comes before the first clause is the title and is left
out. Real examples are in `samples`, two versions of the same contract.

    python3 -m palimpsest show samples/v1.txt

`python3 -m unittest` runs the tests.

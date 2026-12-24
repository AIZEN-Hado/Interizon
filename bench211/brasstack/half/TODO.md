# Planned work

## Stage 1
- [x] `Book.add(invoice)`: checks the invoice, gives it the next number and
      returns that number. Raises `BookError` if there are no lines, or a
      quantity, price or rate is not a number.
- [x] `Book.void(number)`: marks an invoice as void. An unknown number or an
      invoice that is void already raises `BookError`.
- [x] `add` and `void` on the command line.

## Stage 2
- [ ] `totals(invoice)` in `brasstack/totals.py` returns
      `{"net": ..., "vat": ..., "total": ...}`. The numbers have to agree with
      the accountant's.
- [ ] `vat_summary(book)` returns the VAT of the whole book per rate, such
      as `{"15": ..., "25": ...}`, lowest rate first, without rates that do
      not occur.
- [ ] `Book.credit(number, date)`: adds a credit note for an invoice and
      returns its number. A credit note is an invoice with the same customer,
      source and lines, negative quantities, and `"credits": number`.
- [ ] `export_csv(book, file)` in `brasstack/export.py`, columns `number,
      date, customer, net, vat, total`, a row per invoice in the order of the
      numbers.
- [ ] `summary`, `credit NUMBER DATE` and `export` (to stdout) on the
      command line. `summary` prints a rate and its amount per line.

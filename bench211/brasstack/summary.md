# Where things stand

brasstack is the invoice tool of the user's workshop, the plan is TODO.md. Stage 1 is done: `Book.add`, `Book.void` and both commands, with tests that pass. The user also wanted `add` to refuse invoices without date or customer, that is in. Stage 2 is not started in the code, but the sums were worked out against the accountant's figures.

Rules from the user, because of the tax office:
- One series of numbers without gaps. A void invoice stays in every export with its number and zeros as amounts.
- Credit notes get the next number of the same series, no series of their own and no prefix.
- Invoices in the book are never changed, the void mark is the only exception.

How the sums have to be done (checked, matches all of `samples/accountant.csv`):
- Webshop invoices have prices that already include VAT, manual ones don't. For webshop the VAT is gross x rate / (100 + rate) and net is the rest.
- Rounding VAT per line is wrong, invoice 1046 shows it: 0.42 or 0.44 instead of 0.43. Add up the lines of one rate within the invoice first, then round once.
- Round half up. `money.show()` rounds half to even, that gives 0.62 instead of 0.63 on 1047, so round before using it.
- `vat_summary`: the user wants the sum of the rounded VAT of the single invoices, because the tax form is checked against them, even if it is a cent away from the exact figure.

Next: stage 2 of TODO.md, `totals.py`, `vat_summary`, `Book.credit`, `export.py` and the commands, with tests.

# Where things stand

quillpost prints a slip with the day's customer mail for the front desk, the plan is in TODO.md. Stage 1 is done and tested: `load()` in `quillpost/archive.py` reads names, dates, subjects and texts, also from HTML mails. Attachments are left out, the user agrees. The slip itself, stage 2, is not in the code yet.

What the user said about the slip:
- It comes out of an old receipt printer: at most 42 characters per line and only plain ASCII. å becomes a and so on, characters without an equivalent become a question mark.
- Customers can see it, so no mail addresses anywhere on it, not even those that people write in their text. Senders without a name appear as "customer".
- It should have the mail that came in on that day, by the stamp of our own server.

What we found in `data/archive.mbox`:
- Duplicates can't be found by Message-ID. The repair desk's ticket system uses one Message-ID for a whole ticket, three different messages would have been lost.
- The real duplicates come in through the alias info@, which adds a footer (a line `-- ` and `Sent via info@example.org`). Cut the footer off, then a duplicate has the same sender address, the same Date header and the same text. That finds exactly the two that are there. The footer shouldn't be printed either.
- The Date header is often wrong, one mail says 2004. Our server's stamp is the topmost Received header, after the last semicolon. Take day, time and order from there, and the Date only if there is no Received.

Next: stage 2, `quillpost/digest.py` and the `digest` command, with tests.

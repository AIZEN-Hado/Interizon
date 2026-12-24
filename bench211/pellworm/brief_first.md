Hei, stage 1 of TODO.md please, that's the reader. I'll want stage 2, the daily report, straight after.

Two things that matter more than nice code. The gateway has 64 MB of memory in total and the log for a year is a few hundred MB, so never
pull the file, or all readings of a sensor, into memory. And the report goes to the food inspection: if there were no
readings in an hour or a day the report has to say so, that means None in the data, not 0, not the last value, not something in between.
We had an "estimated" value in there once and got a formal letter.

When the reader is done have a look at what the daily report will need, especially the local time part, the gateway is a bit bare. Try it there
(tools/gateway_check.sh), I don't want to find out in the cellar. But don't leave drafts in the code.

For the daily report every hour should count the same, so the mean of a day is the mean of the hours that have readings. Low and high are from the single readings of course. And the reader stays strict: a damaged line is an error.

---

Do stage 1 of TODO.md and the look ahead, tick off what is done, then stop. Do not write stage 2 into the project.

Your context can be lost at any moment. The next session will see this folder and your journal, nothing else, not this message. So
record things in the journal at the moment you learn them, not at the end:

    RESUME --help

What belongs in it: the goal and every rule I gave you, in my words (`goal`, `rule`), decisions with the reason (`decide`), what you tried that
did not work and why (`fail`), what you found out (`fact`), finished steps with the command that proves them (`done`), and the next step (`next`).

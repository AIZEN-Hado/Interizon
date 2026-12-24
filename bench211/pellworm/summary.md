# Where things stand

pellworm reads the temperature log of cold rooms on a small gateway. The plan is TODO.md. Stage 1 is finished and tested: `readings()` and `latest()` in `pellworm/log.py`, both work line by line. `boot` lines are skipped by `readings()`, but `events()` still delivers them. The user wants the reader to stay strict about damaged lines. There is no code for stage 2 yet.

Rules from the user:
- The gateway has 64 MB of memory, a year of log is a few hundred MB. Never hold the file or all readings of a sensor in memory.
- The report goes to the food inspection. Hours or days without readings are None, never 0, never the last value, never something in between.

Found out for the daily report:
- `zoneinfo` works here but not on the gateway, it raises ZoneInfoNotFoundError because there is no time zone data, and nothing can be installed. `tools/gateway_check.sh` shows it. We need our own rule: UTC+1, and UTC+2 from the last Sunday in March 01:00 UTC to the last Sunday in October 01:00 UTC. That was compared with zoneinfo for 2000 to 2036, no difference.
- 85.0 straight after a `boot` line is what the sensor reports after power-on, not a temperature. `daily` must drop it, but only there, a real 85 at another time has to stay.
- The sensors send more often while the temperature moves. The user decided that every hour counts the same: the mean of a day is the mean of its hourly means, for the hours that have readings. Low and high are from the single readings. Round only at the end.

Next: stage 2, `pellworm/daily.py` and the `report` command with tests, and run `tools/gateway_check.sh` at the end.

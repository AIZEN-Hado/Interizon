# Planned work

## Stage 1
- [x] `readings(path, sensor=None)`: a generator of `Reading(time, sensor,
      value)`, time in seconds since 1970. Empty lines and lines starting
      with `#` are skipped. A line that cannot be read raises `LogError` with
      the line number.
- [x] `latest(path)`: the last reading of each sensor, as a dict.

## Stage 2
- [ ] `daily(path, sensor)` in `pellworm/daily.py`: a generator with one dict
      per day, from the sensor's first day to its last, also for days in
      between without readings. Days and hours are local time in Stockholm.
      - `date`: such as `"2025-03-30"`
      - `low`, `high`, `mean`: of that day, `mean` rounded to 2 decimals
      - `hourly`: a list with the mean of each hour of the day, rounded to 2
        decimals. A day has 24 hours, or 23 or 25 when the clock changes.
- [ ] `python3 -m pellworm report SENSOR FILE` prints a line per day: date,
      low, high, mean.

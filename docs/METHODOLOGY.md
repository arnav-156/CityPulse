# Methodology

Code: `src/citypulse/`. Each section names its module.

## 1. Data preparation (`ingestion/`, `validation.py`)

- Raw files are never edited. URL, SHA-256, size and time of each are in `data/manifests/`.
- **Missing stays missing.** An hour lacking any quarter-hour is null. Nothing is interpolated.
- FASTag reports are read from PDF word positions or Excel. Classes must add up to the printed total.
  Excel wins if a month has both. Two rows for one plaza in one month are summed (it changed office); a name
  that *usually* has two rows is two plazas and gets an office suffix.
- Plaza coordinates are matched by name and accepted only within 250 km of the office's other plazas.
- Counts, never amounts, are analysed, because the 2025 Annual Pass broke the amounts.

## 2. Signatures and forecasts (`signatures.py`)

A signature is the 10%, 50% and 90% quantile of volume for each hour of the week. Four forecasters: flat mean;
hour-of-week mean over 52 weeks; hour-of-week median over 8 weeks; LightGBM on the log ratio to that median
with calendar features. Each is refitted at the start of every month on earlier hours only (at most 110 weeks).

All intervals come from the same step: the 80th percentile of absolute log errors over the previous 90 days,
by sensor and hour of day, shifted so that no value sees its own error.

*Fingerprint test:* each complete later week goes to the sensor with the closest earlier signature. High accuracy
needs signatures that are both distinct and stable. Weeks are divided by their mean, so level gives no hint.

## 3. Anomaly detection (`anomaly.py`, `events.py`)

Fixed threshold, historical average, hour-of-week robust score (median and MAD), forecast error scaled by
its usual size (two forecasters), CUSUM on those errors, Isolation Forest on volume and speed. A
day's score is its worst three-hour run.

- Threshold: the 2023 quantile that gives 0.25 alarms per sensor-week. Then frozen.
- Labels: event days (plus the day after) at sensors near the venue, 2024-25.
- Metrics: PR-AUC with a week-block bootstrap, event recall, delay, alarms outside events. **No point
  adjustment.** Unlabelled days are not proven normal, so precision is a lower bound.
- Synthetic changes are injected as a separate sensitivity check, never counted as real-world validation.

An anomaly record lists what coincided with it (registry event, bank holiday, weather, speed drop, zero counts).
Confidence in an explanation never exceeds "medium", because coincidence is all that is checked.

## 4. Event impact (`impact.py`)

**English events.** Daily log volume, minus the mean of the same weekday up to four weeks before and after
(event days excluded), averaged near the venue, minus the same at sensors near other venues. *Assumption:*
without the event, both groups would have moved alike relative to their usual weekday. *Checks:* the same
estimate one and two weeks earlier and later; reference windows of 2 and 6 weeks; the same design on speed.
*Inference:* the estimate is compared with every event-free window that starts on the same weekday. Averages
over yearly editions redraw one such window per year.

**Maha Kumbh.** For each plaza: log cars per day in the month, minus the mean of the previous November and
December, minus the average of the same difference in 2023, 2024 and 2026. The effect is the mean within
100 km minus the median beyond 600 km. *Placebo in space:* the same contrast around every plaza more than
600 km away. *Placebo in time:* the same for February of other years. *Second design:* a demeaned
synthetic control from regions beyond 600 km, fitted on 2022-24.

**Diwali and Eid.** Mean log cars per day over plazas present in every month, on trend, month-of-year,
weekend share, a level shift at the Annual Pass, and the share of the festival window in each month
(Bell-Hillmer). Only movement of the festival between months identifies the effect. The null permutes the
festival's dates across years.

All p-values come from placebo distributions, so 1/(N+1) is the smallest possible. Families of tests are
adjusted with Benjamini-Hochberg.

## 5. Resolution study (`experiments/exp4_resolution.py`)

The English events are re-estimated from weekly and monthly means with the matching design. For tolls, the
spread of ordinary month-specific changes gives the smallest change detectable with 80% power, by event
length and number of plazas.

## Reading the numbers

Effects are averages of log changes, shown as percent with exp(x) - 1. A count is a passage of a vehicle past
a point: not a trip, not a visitor. **Lower counts can mean congestion or closure instead of less demand.**

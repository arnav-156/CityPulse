# Final research report

December 2026. Numbers come from `artifacts/metrics/*.json`; [METHODOLOGY](METHODOLOGY.md) explains how each was
made and [KNOWN_LIMITATIONS](KNOWN_LIMITATIONS.md) what they cannot support.

## Summary

1. **Maha Kumbh 2025 (India, monthly tolls).** In February 2025, cars at the 15 toll plazas within 100 km of
   the Sangam in Prayagraj were 190% above their counterfactual, or 2.9 times it (95% range +96% to +234%,
   p = 0.003). The effect shrinks steadily with distance, was gone in March, and does not appear in other years.
2. **Diwali and Eid (India, monthly tolls).** No detectable effect. Monthly totals are too coarse to tell.
3. **English events (daily sensors).** Of seven yearly events, only the British Grand Prix clearly changed
   daily counts: 31% *fewer* vehicles, at much lower speeds. That fits congestion or traffic control, not less demand.
4. **Resolution.** The Grand Prix effect is clear in daily data in all four years. It is not detected in weekly
   or monthly totals of the same sensors.
5. **Anomaly detection.** Detectors that know the hour of the week score higher than a fixed threshold.
   They are still far from usable alone: about 5% of flagged sensor-days belong to a listed event.
6. **Not answered.** City-level festival-day detection in India. No suitable data were obtained.

## Q1. Are weekly signatures distinct and stable?

England, 20 sensors. Models were refitted every month on earlier data only and tested on 2024-25.

| Forecast | MASE | WAPE | 80% interval holds |
|---|---|---|---|
| One average per sensor | 6.05 | 64.9% | 78.4% |
| Hour-of-week mean, 52 weeks | 0.99 | 10.7% | 79.3% |
| Hour-of-week median, 8 weeks | 0.94 | 10.2% | 79.3% |
| **LightGBM on that median** | **0.77** | **8.4%** | 79.6% |

LightGBM beat the 8-week median in 87% of 381 sensor-months. Most of the gain over a flat average already
comes from knowing the hour of the week.

Matching a later week to the closest earlier signature named the right sensor in 82% of 1,415 weeks, on shape
alone (chance 5%). 105 of the 260 errors stayed within the same venue group, so neighbours look alike.

**Delhi**, one location, 40 days: the median of the last 10 days predicts queue density with a mean error of
0.077, against 0.130 for a flat average. Cameras can be told apart in 65% of days (chance 17%), but two of the
six cannot (19% and 31%).

**Toll plazas:** a plaza's seasonal profile resembles itself in another year (median correlation 0.63, against
-0.01 with other plazas). It is not a fingerprint: only 9.8% are matched to themselves first (chance 0.1%).

## Q2. Does context improve anomaly detection?

Thresholds were fixed on 2023 at one alarm per sensor every four weeks. The test is 14 dated events in 2024-25.

| Detector | PR-AUC (95% interval) | Events flagged | Expected by chance | Other alarms per sensor-week |
|---|---|---|---|---|
| Forecast error, LightGBM | 0.056 (0.021 to 0.141) | 9 | 2.6 | 0.32 |
| Forecast error, 8-week median | 0.050 (0.019 to 0.128) | 6 | 2.4 | 0.33 |
| Hour-of-week robust score | 0.041 (0.021 to 0.068) | **11** | 2.2 | 0.33 |
| CUSUM on LightGBM errors | 0.041 (0.017 to 0.097) | 3 | 1.6 | 0.21 |
| Isolation Forest | 0.039 (0.018 to 0.074) | 6 | 2.5 | 0.28 |
| Historical average | 0.031 (0.015 to 0.061) | 7 | 1.9 | 0.26 |
| Fixed threshold | 0.015 (0.009 to 0.023) | 6 | 2.7 | 0.30 |

A random ranking would score about 0.014. What this supports:

- Context points the right way: every context-aware method scores 2 to 4 times the fixed threshold, whose interval
  includes chance. With 14 events the intervals are wide, and even the best two just touch the fixed threshold's.
- **LightGBM is not shown to be the best detector.** All intervals overlap among the context-aware methods, and the
  simple hour-of-week score flags more events. A better forecast did not clearly give better detection.
- CUSUM flags no more events than chance would (p = 0.20).
- Low precision is a lower bound: closures, crashes and weather are real anomalies without a label.
- Goodwood events are flagged on weekend mornings: from about 05:00, traffic runs 66% to 137% above
  expectation, which fits visitors arriving. The daily total barely moves (next section). Hourly data show what daily totals hide.

As a supplement only: with artificial changes, the LightGBM detector found 75% of halved volumes but 11% of 30%
drops. Smaller changes go unnoticed. This is a sensitivity check, not real-world validation.

Of the 432 published anomalies in 2024-25, 76% coincide with something known (holiday, event, weather, low
speed, zero counts). These are coincidences, not established causes.

## Q3a. Yearly events in England

Four editions each, 2022-25. p-values from placebo dates, adjusted for seven events.

| Event | Vehicles | 95% range | p, adjusted | Speed |
|---|---|---|---|---|
| **British Grand Prix** | **-30.6%** | -37.3% to -23.8% | **0.001** | -28% |
| Glastonbury Festival | -6.5% | -15.2% to +0.2% | 0.25 | none |
| Goodwood Festival of Speed | +6.3% | -2.7% to +11.1% | 0.24 | -2.8% |
| Grand National | +4.1% | -2.5% to +11.7% | 0.27 | none |
| Goodwood Revival | +4.0% | -7.6% to +9.9% | 0.27 | -2.1% |
| Download Festival | +2.8% | -7.4% to +8.8% | 0.39 | -2.1% |
| Creamfields | +2.1% | -11.8% to +44.7% | 0.58 | -3.3% |

![English events](../artifacts/figures/england_events.png)

At Silverstone, all three sensors on the A43 lost vehicles on Saturday and Sunday in every year, while speeds
fell from about 64 mph to 31-55 mph. **A lower count here does not mean fewer people came.** Small but significant
speed drops appear at four other events (adjusted p < 0.02) without a clear change in counts. The Creamfields
estimate cannot be separated from the bank holiday it always falls on.

## Q3b. Maha Kumbh 2025

Held 13 January to 26 February 2025. Change in cars per day against November-December, minus the same seasonal
change in 2023, 2024 and 2026, minus plazas beyond 600 km.

| Within 100 km | January | February | March (after) |
|---|---|---|---|
| Cars | +45% (p 0.003) | **+190% (p 0.003)** | -4% (p 0.50) |
| Light commercial | +27% (p 0.008) | +109% (p 0.003) | +3% (p 0.48) |
| Buses, 2-axle trucks | +15% (p 0.10) | +84% (p 0.003) | 0% (p 0.93) |
| 4 to 6-axle trucks | -13% (p 0.12) | **-53% (p 0.003)** | -4% (p 0.44) |

![Change by distance](../artifacts/figures/kumbh_by_distance.png)

p = 0.003 is the smallest value the 373 placebo locations allow.

**Checks.**
- *Other years:* the same calculation for February 2023, 2024 and 2026 gives +9%, 0% and -7%, none significant.
- *Second design:* a synthetic control over January and February gives +0.62 log points (+86%), and +0.98 for
  February alone, close to the main estimate. Its p-value, 0.0625, is the lowest that 15 donor regions allow.
- *Choices:* other baselines give 1.03 to 1.11 log points at 100 km. A radius of 50 km gives more, 200 km less.
- *Second implementation:* a separate SQL version gives the same estimate to three decimals.

**Scale.** Plazas within 200 km recorded about 7.3 million more car passages in February than expected, and 1.6
million more in January. One car passing three plazas counts three times, so **this is not a visitor count.**

**Causal reading.** Timing, distance, the return to normal and the quiet other years all point to the festival
as the cause of the rise in cars. The fall in heavy trucks fits diversions and entry limits, but we did not
collect the orders that would confirm it.

## Q3c. Diwali and Eid

668 plazas over 59 months. Diwali +4.2% cars (p = 0.27), Eid -0.9% (p = 0.57); no choice of window from the day
itself to ten days either side comes close to significance. Dussehra, Holi and Raksha Bandhan
move too little between months to be estimated at all, and we report them as not identifiable.

**This is not evidence that Diwali does not change traffic.** At one plaza, a three-day change would have to exceed
about 210% to be found in monthly data, and still about 28% averaged over 50 independent plazas.

## Q4. What coarser data hide

![Resolution](../artifacts/figures/resolution.png)

The same 25 English events, estimated from daily, weekly and monthly totals of the same sensors:

| Totals by | Events found at p < 0.05 | Which |
|---|---|---|
| Day | 4 | the Grand Prix, all four years |
| Week | 1 | Goodwood Festival of Speed 2022 |
| Month | 0 | |

With 25 tests, about one false find is expected at each level, so the single weekly find means little.
Together with Q3b this gives a rule of thumb: monthly tolls can show a six-week gathering that triples
traffic. They cannot show a festival of a few days.

## Novelty

We did not find a plaza-level study of the Maha Kumbh that uses these toll counts with a counterfactual, nor one
that estimates the same events at three resolutions. That is "not found in our search" of about 30 papers,
not proof. The methods themselves are standard.

## Is this ready to publish?

**No, but the Maha Kumbh and resolution results could grow into a paper.** Before that:

1. a systematic literature search;
2. daily toll or ATCC counts ([request drafted](DATA_REQUEST_ATCC.md)) to time the effect and test festival days;
3. coordinates for the 592 plazas without a match, and road distance instead of straight-line distance;
4. official diversion orders, to separate demand from restrictions;
5. review by someone outside the project. The checks here were made by the same author as the analysis.

# Known limitations

## What the project cannot say

1. **No festival-day detection in India.** No multi-year daily or hourly Indian data were obtained. The gate
   in the brief is closed.
2. **The monthly Diwali and Eid results are nulls, not zeros.** A monthly total can hide a large change that
   lasts a few days.
3. **The Maha Kumbh estimate is not visitor numbers.** A car passing three plazas counts three times, and
   pilgrims also came by train, bus and on foot. National tolls also miss non-toll roads.
4. **Cause is argued, not proven.** Timing, distance, the return to normal in March, and null results in other
   years all point to the festival. Any diversions or road works tied to the festival are part of
   the estimate and cannot be separated.
5. **English results do not transfer to Indian cities.** Lane discipline, vehicle mix and event types differ.
6. **Delhi results come from one location in 40 days of 2020,** partly under pandemic conditions, and measure
   density, not volume.

## Data

- 22% of sensor-hours are missing. Several sensors have a year or more without data, so the number of
  sensors behind each event differs (it is listed for each estimate).
- 592 of 1,361 plazas have no coordinate match and are absent from distance analyses. If the missing ones
  near Prayagraj differ from the others, the estimate shifts. Only 4 plazas lie within 50 km.
- Two toll plazas with one name are told apart by office. If an office is renamed, the series may split.
- IIT Delhi and IHMCL state no licence. Their raw files stay out of the repository.
- The event registry is small and hand-made. Wikipedia and ticket sites support many dates.

## Methods

- English impact uses 1 to 4 sensors per venue. A single closure can move an estimate.
- Creamfields always falls on a bank holiday weekend, so its effect cannot be separated from the holiday.
- Placebo circles around plazas overlap, so they are not independent, and the p-value is approximate.
- The synthetic control has 15 donor regions. Its smallest possible p-value is 0.0625, which is what it gets.
- The control years for the Maha Kumbh include 2026, after the event. Leaving it out changes little.
- Detector labels cover only registry events (14 in the test period). Precision is a lower bound, and the
  detectors cannot be ranked against each other with confidence.
- One of the 20 sensors (7733) has no usable data in the test period.
- Anomaly explanations are coincidences in time and place. Their confidence levels are rules, not calibrated.
- The analysis was not pre-registered (see [RESEARCH_PLAN](RESEARCH_PLAN.md)).

## Product

- The dashboard reads fixed results. There is no live feed, sign-in, or tested deployment.
- Base maps come from OpenFreeMap and need an internet connection.

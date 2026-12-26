# Data catalogue

Checked in December 2026. "Verified" means the file or endpoint was opened during this project, not that
the publisher's claims are correct. Checksums and retrieval times are in `data/manifests/`.

## Used

| | IIT Delhi traffic density | IHMCL FASTag monthly reports | National Highways WebTRIS |
|---|---|---|---|
| Source | [dataset page](https://delhi-trafficdensity-dataset.github.io/) | [IHMCL reports](https://ihmcl.co.in/etc-transaction-reports/) | [WebTRIS API](https://webtris.nationalhighways.co.uk/) |
| Geography | one signal-controlled location, Delhi | toll plazas on Indian national highways | motorways and trunk roads, England |
| Period | 40 days, 12 Sep to 19 Dec 2020 | Jan 2022 to Nov 2026, every month | 2022 to 2025 (used here) |
| Resolution | 1 second, 07:00 to 22:00 | **calendar month** | 15 minutes |
| Units | 6 cameras, 2 density measures each | plaza x vehicle class | 20 sensors picked near event venues (of 20,076 sites) |
| Measures | share of road covered (queue, stopped) | transactions and amount | vehicle count, mean speed, length class |
| Access | direct download | direct download (PDF, Excel, zip) | open API, no key |
| Licence | none stated | none stated | Open Government Licence v3.0 |
| Redistribution | no | no raw files; derived results only | yes, with attribution |
| Good for | short-term patterns in Indian mixed traffic | month-level changes, very large or long events | dated events, anomaly tests |
| Not for | festivals, seasons, vehicle counts | any day-level claim | claims about Indian traffic |

Supporting: [ForceGT/india-toll-plazas](https://github.com/ForceGT/india-toll-plazas) for plaza coordinates,
[gov.uk bank holidays](https://www.gov.uk/bank-holidays.json), Google's public Indian holiday calendar
(dates only), [Open-Meteo](https://open-meteo.com/) reanalysis weather for venues (CC BY 4.0),
and `data/metadata/events.csv`, the hand-made event registry with a source for each entry.

### Corrections to the brief, found by opening the files

- **IIT Delhi** has 12 values per second because there are 6 cameras with 2 measures each. Sampling is 1 Hz,
  not 12 Hz per camera. The recording skips 11 October to 15 November 2020, so it misses Diwali.
- **IHMCL** publishes a full monthly series from January 2022. Third-party portals list several of those
  months as missing.
- **FASTag Annual Pass** (from 15 August 2025): mean toll per car falls from about Rs 72 to Rs 46 while counts
  stay smooth. Counts seem to include pass trips and amounts do not, so only counts are used.
- From April 2026 the reports exist as both PDF and Excel. All 2,499 rows compared agree exactly.

## Checked, not used

| Source | Finding | Status |
|---|---|---|
| IHMCL ATCC (automatic counters) | IHMCL describes 5,100+ locations with seven-day surveys twice a year. No raw files on the page; the survey viewer has an untrusted TLS certificate, which was not bypassed | request drafted: [DATA_REQUEST_ATCC](DATA_REQUEST_ATCC.md) |
| HERE traffic history | documentation lists India and several years of history | commercial licence, not bought |
| UVH-26 (Bengaluru cameras) | CC BY 4.0, about 90 GB of still images for vehicle detection | no time series, not downloaded |
| Bengaluru Metro hourly ridership (RTI release) | ODbL, 1 to 19 August 2025 | too short for this question |
| Geofabrik India road extract | 1.7 GB, ODbL | not needed for the current questions |
| UCI Metro Interstate | one US station, hourly | WebTRIS does the same job with controls |

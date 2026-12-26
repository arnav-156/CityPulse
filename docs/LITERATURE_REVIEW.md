# Literature review

Searched in December 2026 with Consensus (three results per query on the free tier) and web search. Entries
rest on **abstracts**, not full texts, so methods and limitations are only as complete as the abstract. This is
a scoping review, not a systematic one. "ns" means the abstract does not say.

## Comparison matrix

### Events, holidays and traffic

| Paper | Venue | Problem | Data, place, resolution | Method | Main finding | Limitation, relevance here |
|---|---|---|---|---|---|---|
| [Statistical Investigations of Statutory Holiday Effects on Traffic Volumes](https://consensus.app/papers/details/w:d1498773-a060-462d-a6c4-83fa5b163329/?utm_source=claude_code), Liu et al. 2006 | TRR | holiday effects | highway counts, Alberta; hour to week | chi-square and binomial tests | clear daily and hourly effects, many weekly ones | no control roads; supports testing at several resolutions |
| [Use of Taxi-Trip Data in Analysis of Demand Patterns](https://consensus.app/papers/details/w:b38c3d6a-9cc1-4167-9a31-a54d0bd86dc2/?utm_source=claude_code), Markou et al. 2017 | TRR | detect and explain demand anomalies | taxi trips, New York | normal baseline, kernel density | anomalies line up with weather, holidays, parades | explanation by coincidence; same detect-then-explain structure as here |
| [Detection, analysis and prediction of traffic anomalies due to special events](https://consensus.app/papers/details/w:739f2ab4-e205-4c9b-a25d-c1e28d690094/?utm_source=claude_code), Markou 2020 | thesis | same, plus prediction | taxi and network data | event data from the internet | event information helps | single-city focus |
| [Analyzing Traffic Impacts of Planned Major Events](https://consensus.app/papers/details/w:b83806a8-08c2-4992-99f5-6c935ca624e5/?utm_source=claude_code), Giuliano et al. 2021 | TRR | stadium events | highway and arterial data, Los Angeles | random forest and others | impact depends on arrival timing and distance | closest to our English study; we add placebo inference |
| [Understanding changes in traffic demand during Tokyo 2020](https://consensus.app/papers/details/w:d55586ed-a262-4394-8dca-bdf63f520f31/?utm_source=claude_code), Dantsuji et al. 2024 | TR-A | mega-event and demand management | Tokyo | separates event and toll factors | -2.9% on weekends and holidays, +4.6% on weekdays | shows that an event can cut or raise traffic |
| [Demand or Congestion? Disentangling Event-Related Emissions](https://consensus.app/papers/details/w:83a98176-c05d-4d9e-bb0c-289446a9ff51/?utm_source=claude_code), Bin Zahid et al. 2026 | preprint | separate demand from congestion | detectors, I-15 | difference-in-differences, opposite direction as control | most of the effect is demand | not peer reviewed; same warning we meet at Silverstone |
| [Highway traffic volume considering weather and festival impacts](https://consensus.app/papers/details/w:29b43468-f5e3-4c15-b507-1cfd614364bf/?utm_source=claude_code), Lin et al. 2022 | Travel Behaviour and Society | volume under Spring Festival and weather | highways, Greater Bay Area | regression and random forest fusion | V-shaped curve in the festival | prediction, not impact estimation |
| [Congestion on expressways during public holidays: a survey](https://consensus.app/papers/details/w:d2726d5a-7b1d-483b-aa4b-4d71b15c8a19/?utm_source=claude_code), Zheng et al. 2026 | Sensors | survey | expressways | review | short surges with uneven space-time pattern remain hard | motivates high resolution |

### India

| Paper | Venue | Problem | Data | Method | Main finding | Limitation, relevance here |
|---|---|---|---|---|---|---|
| [PCU-ST-GCN](https://consensus.app/papers/details/w:0b2967af-f7d4-44c4-b8af-f64099e5936f/?utm_source=claude_code), Shukla et al. 2026 | IJCSE | forecasting with cultural events | intersections, Kanpur-Lucknow-Prayagraj, June to November 2025 | graph network | 7.2% MAPE at 15 minutes | the abstract claims lower *Kumbh* error, yet the data start after the Kumbh ended in February 2025; treat with caution |
| [Prediction of Event-Driven Migration](https://consensus.app/papers/details/w:bba0da73-3ceb-4dbf-9ebb-c1f17fef0fff/?utm_source=claude_code), Jaithunbi et al. 2025 | ICACRS | festival migration | ns | deep learning | over 91% sensitivity for surges | data source unclear from the abstract |
| [Interstate Migration in India During COVID-19](https://consensus.app/papers/details/w:7ff406f6-dd75-4abe-825b-10cf0e3ed088/?utm_source=claude_code), Nizam et al. 2022 | J. South Asian Development | migration | mobile visitor registers | descriptive | 44.1 and 26.3 million movements | not public; shows what telecom data could add |
| [Walk accessibility in mass religious gatherings](https://consensus.app/papers/details/w:286c238e-cd8d-4917-977a-559e87368159/?utm_source=claude_code), Karthika et al. 2022 | J. Transport Geography | pilgrim routes | Kumbh, Ujjain | space syntax | distance and direction drive route choice | inside the site; we look at roads up to 600 km away |
| [Capacity planning: Ujjain Kumbh Mela](https://consensus.app/papers/details/w:24999551-9f70-441c-8137-d761ef7b3479/?utm_source=claude_code), Dalal et al. 2021 | Naval Research Logistics | crowd capacity | Ujjain | optimisation | capacity rules | needs demand estimates such as ours |
| [Toll equivalency factors for FASTag lanes](https://consensus.app/papers/details/w:a3bb9148-cccb-4d4e-b803-fdf4e0198ad8/?utm_source=claude_code), Bari et al. 2022 | TRR | lane capacity | video at toll plazas | headways | factors from 1.01 to 2.61 | FASTag used for operations, not for events |
| [Design of toll-plaza: Bengaluru-Chennai](https://consensus.app/papers/details/w:7621f4e4-b57e-4981-9ff6-38dd6c13b15e/?utm_source=claude_code), Malar et al. 2024 | MATEC | plaza design | one plaza | growth factors | lane needs for 2037 | same |

### Anomaly detection and signatures

| Paper | Venue | Problem | Data | Method | Main finding | Limitation, relevance here |
|---|---|---|---|---|---|---|
| [Anomaly detection from the flow-density relationship](https://consensus.app/papers/details/w:c54fb902-3daf-404b-af23-3509187be5c1/?utm_source=claude_code), Kalair et al. 2021 | TR-C | incident detection | M25, England | self-calibrating curves | fewer false alarms where speed is bimodal | same country and operator; supports using speed with volume |
| [A Decomposition Approach for Urban Anomaly Detection](https://consensus.app/papers/details/w:509f56ec-462d-49f1-8bac-f8728c81ebd1/?utm_source=claude_code), Zhang et al. 2019 | IJCAI | urban anomalies | real and synthetic | normal part from context, rest is anomaly | beats alternatives | the residual idea used here |
| [Graph Total Variation on Tensors](https://consensus.app/papers/details/w:c75f7e8c-26e4-447f-b1e5-964ce7e8b1a1/?utm_source=claude_code), Indibi et al. 2024 | ICASSP | group anomalies | urban traffic | low-rank plus sparse tensor | smooth, lasting anomalies | needs a dense network; we have 20 sensors |
| [Graph autoencoder with mirror TCN](https://consensus.app/papers/details/w:297d795b-e195-4318-8ece-5395ca3e4ae2/?utm_source=claude_code), Ren et al. 2024 | Scientific Reports | traffic anomalies | New York | graph autoencoder | best of the models compared | same density problem |
| [Rigorous Evaluation of Time-Series Anomaly Detection](https://consensus.app/papers/details/w:1d387f21-61a3-4849-a037-567d2996e353/?utm_source=claude_code), Kim et al. 2022 | AAAI | evaluation | benchmarks | critique | point adjustment lets random scores look state of the art | we do not use point adjustment |
| [Fancy Algorithms and Flawed Evaluation](https://consensus.app/papers/details/w:34374e65-be8e-4477-bc25-57eb963beca3/?utm_source=claude_code), Sehili et al. 2024 | LNCS | evaluation | benchmarks | PCA baseline | simple baseline beats many deep models | baselines first |
| [Pairwise hybrid clustering of traffic volume](https://consensus.app/papers/details/w:95842eab-8059-451f-8792-8548f9e22b34/?utm_source=claude_code), Taheri Sarteshnizi et al. 2023 | Transportmetrica B | temporal patterns | Melbourne | PCA, K-means | finds dissimilarities other clustering misses | signatures as clusters |
| [GIS-based clustering of count stations](https://consensus.app/papers/details/w:c81aae8e-ffa5-451a-9acb-bb13bc15a288/?utm_source=claude_code), Hasan et al. 2020 | TRR | pattern groups | continuous counters, Michigan | spatial clustering | 12 groups, stable between years | supports stable signatures |
| [Commuting patterns from public transit](https://consensus.app/papers/details/w:94c7b1d5-6a9c-4581-a0a1-c167ad5cdc73/?utm_source=claude_code), Verma et al. 2021 | J. Urban Mobility | station profiles | transit | decomposition | profiles reflect land use | transit, not road |

### Identification and inference

| Paper | Venue | Use here |
|---|---|---|
| [Using Synthetic Controls](https://consensus.app/papers/details/w:b098a5cd-2a94-44d9-b473-4cd7ca8d9332/?utm_source=claude_code), Abadie 2021 | JEL | second design for the Maha Kumbh |
| [Inference for Synthetic Controls via Refined Placebo Tests](https://consensus.app/papers/details/w:41423c39-43e9-46d0-b499-8e9545210343/?utm_source=claude_code), Lei et al. 2024 | working paper | explains why few donors limit the smallest possible p-value |
| [Modeling Lunar Calendar Holiday Effects in Taiwan](https://consensus.app/papers/details/w:33d7f048-c8f4-46fe-b3ee-9e32d300f229/?utm_source=claude_code), Lin et al. 2003 | TEFP | moving-holiday regressors, used for Diwali and Eid |
| [Seasonal Adjustment of China's Monthly Data](https://consensus.app/papers/details/w:dcfe335d-8843-4f9c-946c-ba81abd21e35/?utm_source=claude_code), Song 2020 | Open J. Statistics | same idea |
| [STAHL decomposition](https://consensus.app/papers/details/w:6f897610-1abf-413b-8815-4f37f5ea8990/?utm_source=claude_code), Haller et al. 2025 | J. Official Statistics | alternative for daily data |

## What we did not find

In these searches we found no plaza-level econometric study of a festival or the Maha Kumbh with IHMCL counts,
and no study that estimates one set of events at daily, weekly and monthly resolution to measure what monthly
data hide. **This is "not found in our search", not proof of novelty.** A systematic search of Scopus, Web of
Science and TRID is needed before claiming it. One grey-literature report, Dun & Bradstreet's
[Kumbhonomics 2025](https://dnb.co.in/files/reports/Kumbhonomics-2025.pdf), cites IHMCL data for about 2.1 million
cars entering Prayagraj. It reports totals, not a counterfactual.

Thin areas in this review: concept drift, graph forecasting models, and inferring activity from traffic.

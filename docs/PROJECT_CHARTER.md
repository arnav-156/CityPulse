# Project charter

## Question

Can traffic data tell us what is normal at a place, notice when something is not, and estimate how
much a known event changed movement, without confusing those three things with each other or with
proof of cause?

## Four claims kept apart

| Claim | What supports it here | What does not |
|---|---|---|
| **Detection**: traffic was unusual | score above a threshold fixed on earlier data | knowing why |
| **Association**: it coincided with an event | event registry with sources and dates | the anomaly alone |
| **Impact**: traffic differed from its counterfactual by X | difference-in-differences, synthetic control, placebo tests | before/after comparison |
| **Causal reading** | design assumptions argued case by case, checks on neighbouring weeks | a small p-value |

## In scope

- Signatures, anomaly detection and event impact on **obtained** data (see [DATA_CATALOG](DATA_CATALOG.md)).
- Honest comparison of simple and learned models on future data.
- What temporal resolution is needed to see an event at all.
- API and dashboard over the computed results.

## Out of scope

- Identifying or following people, vehicles or devices. Every input is an aggregate count or density.
- City-level festival-day detection in India. No multi-year, high-resolution Indian data was obtained,
  so the mandatory gate in the brief stays **closed**.
- Paid data, paid services, live operation.

## Success criteria

1. Every number in a report traces to a script, a table and a checksummed source file.
2. Baselines come first; a complex model is kept only if it wins on future data.
3. Null and negative results are reported next to positive ones.
4. A reader can tell which statements rest on Indian data and which on English data.

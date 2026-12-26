"use client";
import { useMemo, useState } from "react";
import { Card, Chart, Pending, type Row, Table, num, pct, useApi } from "@/lib/ui";

const day = (iso: string, shift = 0) => new Date(Date.parse(iso) + shift * 864e5).toISOString().slice(0, 10);
const when = (iso: string) => iso.slice(0, 16).replace("T", " ");
const NAMES: Record<string, string> = {
  static_threshold: "Fixed threshold", historical_average: "Historical average", seasonal_robust_z: "Hour-of-week robust score",
  isolation_forest: "Isolation Forest (volume and speed)", residual_recent_median: "Forecast error, 8-week median",
  residual_lightgbm: "Forecast error, LightGBM", cusum_lightgbm: "CUSUM on LightGBM errors",
};

export default function Anomalies() {
  const sites = useApi("/api/sites");
  const result = useApi<Row>("/api/results/exp2_anomaly");
  const [site, setSite] = useState(9083);
  const [why, setWhy] = useState("");
  const [pick, setPick] = useState<Row | null>(null);
  const list = useApi(`/api/anomalies?site=${site}${why && `&explained=${why}`}`);
  const focus = pick?.location === site ? pick : list.data?.[0];
  const series = useApi(focus ? `/api/sites/${site}/series?start=${day(focus.start, -3)}&end=${day(focus.end, 3)}` : null);

  const build = useMemo(() => (color: (n: string) => string) => {
    const d = series.data ?? [];
    const x = d.map((r) => r.time);
    const base = { x, type: "scatter" as const, mode: "lines" as const, hovertemplate: "%{y:,.0f}" };
    return {
      data: [
        { ...base, y: d.map((r) => r.high), line: { width: 0 }, showlegend: false, name: "Expected, high" },
        { ...base, y: d.map((r) => r.low), line: { width: 0 }, fill: "tonexty" as const, fillcolor: color("band"), name: "Expected range (80%)" },
        { ...base, y: d.map((r) => r.expected), line: { width: 1.5, color: color("s1") }, name: "Expected" },
        { ...base, y: d.map((r) => r.observed), line: { width: 2, color: color("s2") }, name: "Observed" },
      ],
      layout: {
        yaxis: { title: { text: "Vehicles an hour" }, rangemode: "tozero" as const },
        shapes: focus ? [{ type: "rect" as const, xref: "x" as const, yref: "paper" as const, x0: focus.start, x1: focus.end, y0: 0, y1: 1, fillcolor: color("mid"), opacity: 0.3, line: { width: 0 } }] : [],
      },
    };
  }, [series.data, focus]);

  return (
    <>
      <h1>Anomaly explorer</h1>
      <p className="lead">Hours in 2024 and 2025 when traffic left its expected range for three hours or more. Explanations are coincidences in time and place, not established causes.</p>
      <div className="controls">
        <label>Sensor
          <select value={site} onChange={(e) => { setSite(+e.target.value); setPick(null); }}>
            {(sites.data ?? [{ site, venue: "…" }]).map((r) => <option key={r.site} value={r.site}>{r.site}: near {r.venue}</option>)}
          </select>
        </label>
        <label>Show
          <select value={why} onChange={(e) => { setWhy(e.target.value); setPick(null); }}>
            <option value="">All anomalies</option>
            <option value="true">With a possible explanation</option>
            <option value="false">Unexplained</option>
          </select>
        </label>
      </div>
      {!list.data ? <Pending of={[list]} /> : !focus ? <p>No anomalies match this choice.</p> : (
        <>
          <Card title={`${when(focus.start)}, ${pct(focus.deviation)} against expectation`} text={`Possible explanation (confidence: ${focus.explanation_confidence}): ${focus.explanations}. ${focus.nearby_anomalies} overlapping anomalies at sensors near the same venue.`}>
            {series.data ? <Chart build={build} label="Observed and expected traffic around the selected anomaly" table={{ rows: series.data, columns: [
              { key: "time", name: "Hour", show: (r) => when(r.time) }, { key: "observed", name: "Observed", n: true, show: (r) => num(r.observed) },
              { key: "expected", name: "Expected", n: true, show: (r) => num(r.expected) }, { key: "speed", name: "Speed, mph", n: true, show: (r) => num(r.speed) }] }} />
              : <Pending of={[series]} />}
          </Card>
          <Card title={`${list.data.length} anomalies, most severe first`} text="Severity is the size of the error compared with that hour's usual error. 1 is the edge of the 80% range.">
            <Table rows={list.data} picked={(r) => r.anomaly_id === focus.anomaly_id} onPick={setPick} columns={[
              { key: "start", name: "Start", show: (r) => when(r.start) }, { key: "hours", name: "Hours", n: true },
              { key: "observed", name: "Observed", n: true, show: (r) => num(r.observed) }, { key: "expected", name: "Expected", n: true, show: (r) => num(r.expected) },
              { key: "deviation", name: "Change", n: true, show: (r) => pct(r.deviation) }, { key: "severity", name: "Severity", n: true, show: (r) => num(r.severity, 1) },
              { key: "explanations", name: "Possible explanation" }]} />
          </Card>
        </>
      )}
      {result.data ? (
        <Card title="How good are the detectors?" text="Tested on dated events in 2024 and 2025 with thresholds fixed on 2023. Other alarms may be real incidents missing from the event list, so precision is a lower bound.">
          <Table rows={result.data.detectors_test_2024_25} columns={[
            { key: "detector", name: "Detector", show: (r) => NAMES[r.detector] ?? r.detector },
            { key: "pr_auc", name: "PR-AUC", n: true, show: (r) => `${num(r.pr_auc, 3)} (${r.pr_auc_ci95.map((v: number) => num(v, 3)).join("–")})` },
            { key: "base_rate", name: "By chance", n: true, show: (r) => num(r.base_rate, 3) },
            { key: "events_detected", name: "Events flagged", n: true, show: (r) => `${r.events_detected} of ${r.events}` },
            { key: "events_expected_by_chance", name: "Flagged by chance", n: true, show: (r) => num(r.events_expected_by_chance, 1) },
            { key: "precision_lower_bound", name: "Precision, at least", n: true, show: (r) => `${num(r.precision_lower_bound * 100)}%` },
            { key: "unlabelled_alarms_per_site_week", name: "Other alarms per sensor-week", n: true, show: (r) => num(r.unlabelled_alarms_per_site_week, 2) }]} />
        </Card>
      ) : <Pending of={[result]} />}
    </>
  );
}

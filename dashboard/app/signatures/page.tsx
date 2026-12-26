"use client";
import { useMemo, useState } from "react";
import { Card, Chart, Pending, type Row, Table, num, useApi } from "@/lib/ui";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const MODELS: Record<string, string> = {
  flat_mean: "One average per sensor", weekly_mean: "Hour-of-week average, last year",
  recent_median: "Hour-of-week median, last 8 weeks", lightgbm: "LightGBM on top of that median",
};

export default function Signatures() {
  const sites = useApi("/api/sites");
  const result = useApi<Row>("/api/results/exp1_signatures");
  const [site, setSite] = useState(9083);
  const s = useApi(`/api/sites/${site}/signature`);

  const build = useMemo(() => (color: (n: string) => string) => {
    const d = s.data ?? [];
    const x = d.map((r) => r.hour_of_week);
    const when = x.map((h) => `${DAYS[Math.floor(h / 24)]} ${String(h % 24).padStart(2, "0")}:00`);
    const base = { x, customdata: when, type: "scatter" as const, mode: "lines" as const };
    return {
      data: [
        { ...base, y: d.map((r) => r.q90), line: { width: 0 }, showlegend: false, name: "90% of weeks below", hovertemplate: "%{y:,.0f}" },
        { ...base, y: d.map((r) => r.q10), line: { width: 0 }, fill: "tonexty" as const, fillcolor: color("band"), name: "Middle 80% of weeks", hovertemplate: "from %{y:,.0f}" },
        { ...base, y: d.map((r) => r.q50), line: { width: 2, color: color("s1") }, name: "Median", hovertemplate: "%{y:,.0f} (%{customdata})" },
      ],
      layout: {
        xaxis: { tickvals: DAYS.map((_, i) => i * 24 + 12), ticktext: DAYS, showgrid: false, unifiedhovertitle: { text: " " } } as object,
        yaxis: { title: { text: "Vehicles an hour" }, rangemode: "tozero" as const },
      },
    };
  }, [s.data]);

  const f = result.data?.fingerprint;
  const delhi = result.data?.delhi;
  return (
    <>
      <h1>Mobility signatures</h1>
      <p className="lead">A signature is the usual range of traffic for every hour of the week, not one average.</p>
      <Card title={`A normal week in 2025 at sensor ${site}`} text="A wide band means the hour varies from week to week, so a deviation there is weaker evidence.">
        <div className="controls">
          <label>Sensor
            <select value={site} onChange={(e) => setSite(+e.target.value)}>
              {(sites.data ?? [{ site, venue: "…", description: "" }]).map((r) => (
                <option key={r.site} value={r.site}>{r.site}: near {r.venue}</option>
              ))}
            </select>
          </label>
        </div>
        {s.data ? (
          <Chart build={build} label={`Weekly traffic signature at sensor ${site}`} table={{ rows: s.data, columns: [
            { key: "hour_of_week", name: "Hour", show: (r) => `${DAYS[Math.floor(r.hour_of_week / 24)]} ${r.hour_of_week % 24}:00` },
            { key: "q10", name: "10%", n: true, show: (r) => num(r.q10) }, { key: "q50", name: "Median", n: true, show: (r) => num(r.q50) },
            { key: "q90", name: "90%", n: true, show: (r) => num(r.q90) }] }} />
        ) : <Pending of={[s]} />}
      </Card>
      {result.data ? (
        <div className="grid">
          <Card title="Which method predicts best?" text="Forecasts for 2024 and 2025, a month at a time, using only earlier data. A MASE below 1 beats repeating last week.">
            <Table rows={result.data.forecasting.test_2024_25} columns={[
              { key: "model", name: "Method", show: (r) => MODELS[r.model] ?? r.model },
              { key: "mase", name: "MASE", n: true, show: (r) => num(r.mase, 2) },
              { key: "wape", name: "Error", n: true, show: (r) => `${num(r.wape * 100, 1)}%` },
              { key: "coverage80", name: "80% range holds", n: true, show: (r) => `${num(r.coverage80 * 100)}%` }]} />
          </Card>
          <Card title="Can a week be traced to its sensor?" text="Each complete later week is matched to the closest earlier signature. This identifies places, never people or vehicles.">
            <Table rows={[
              { name: "England, by shape only", hit: f.shape_only.accuracy, chance: f.shape_only.chance },
              { name: "England, shape and level", hit: f.with_level.accuracy, chance: f.with_level.chance },
              { name: "Delhi cameras, one day", hit: delhi.camera_identification_accuracy, chance: delhi.chance },
            ]} columns={[
              { key: "name", name: "Test" }, { key: "hit", name: "Correct", n: true, show: (r) => `${num(r.hit * 100)}%` },
              { key: "chance", name: "By chance", n: true, show: (r) => `${num(r.chance * 100)}%` }]} />
          </Card>
        </div>
      ) : <Pending of={[result]} />}
    </>
  );
}

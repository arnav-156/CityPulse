"use client";
import { useMemo } from "react";
import PointMap from "@/lib/Map";
import { Card, Chart, Pending, type Row, Table, num, pct, pval, rel, useApi } from "@/lib/ui";

type C = (name: string) => string;
const VEHICLES: Record<string, string> = { car: "Cars, jeeps, vans", lcv: "Light commercial", bus_truck: "Buses and 2-axle trucks", axle4_6: "4 to 6-axle trucks" };
const range = (r: Row) => `${pct(rel(r.lo95))} to ${pct(rel(r.hi95))}`;

function Kumbh({ k }: { k: Row }) {
  const plazas = useApi("/api/plazas");
  const points = useMemo(() => {
    const css = typeof window === "undefined" ? null : getComputedStyle(document.documentElement);
    const v = (n: string, d: string) => css?.getPropertyValue(n).trim() || d;
    return (plazas.data ?? []).filter((p) => p.feb != null).map((p) => {
      const change = rel(p.feb);
      return {
        ...p, size: 3 + Math.min(9, Math.abs(p.feb) * 6),
        color: change > 0.15 ? v("--pos", "#ec4647") : change < -0.15 ? v("--neg", "#257de0") : v("--mid", "#c9c9c9"),
        text: `${p.plaza}\n${num(p.km)} km from the Sangam\nCars in February 2025: ${pct(change)} against the usual pattern`,
      };
    });
  }, [plazas.data]);
  const rings = k.rings.filter((r: Row) => r.to_km <= 600 || r.from_km === 600);
  const name = (r: Row) => (r.from_km === 600 ? "over 600" : `${r.from_km}–${r.to_km}`);
  const build = useMemo(() => (color: C) => ({
    data: [["2025-01", "January", "s1"], ["2025-02", "February", "s2"], ["2025-03", "March (after)", "s3"]].map(([m, label, c]) => {
      const d = rings.filter((r: Row) => r.month === m);
      return {
        x: d.map(name), y: d.map((r: Row) => 100 * rel(r.mean)), name: label, type: "scatter" as const, mode: "lines+markers" as const,
        line: { width: 2, color: color(c) }, marker: { size: 8, color: color(c) },
        error_y: { type: "data" as const, symmetric: false, thickness: 1, width: 3, color: color(c),
          array: d.map((r: Row) => 100 * (rel(r.mean + 1.96 * r.se) - rel(r.mean))), arrayminus: d.map((r: Row) => 100 * (rel(r.mean) - rel(r.mean - 1.96 * r.se))) },
        hovertemplate: "%{y:+.0f}%",
      };
    }),
    layout: { xaxis: { title: { text: "Distance from the Sangam, km" }, type: "category" as const }, yaxis: { title: { text: "Change in cars, %" } } },
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }), [k]);
  const feb = k.main.find((r: Row) => r.vehicle === "car" && r.month === "2025-02");
  return (
    <>
      <Card title={`Maha Kumbh 2025: car traffic within 100 km rose ${num(rel(feb.estimate) * 100)}% in February`} text={`Against November and December, minus the same seasonal change in other years and at plazas over 600 km away. 95% range ${range(feb)}. The festival ran from 13 January to 26 February 2025.`}>
        <Chart build={build} label="Change in car traffic by distance from Prayagraj" table={{ rows: rings, columns: [
          { key: "month", name: "Month", show: (r) => <span className="keep">{r.month}</span> }, { key: "km", name: "Distance, km", show: name }, { key: "mean", name: "Mean change", n: true, show: (r) => pct(rel(r.mean)) },
          { key: "median", name: "Median change", n: true, show: (r) => pct(rel(r.median)) }, { key: "plazas", name: "Plazas", n: true }] }} />
      </Card>
      <Card title="Where cars increased in February 2025" text="Each circle is a toll plaza. Bigger means a bigger change against its own usual pattern. Other local causes, such as a new road, also show up here.">
        {plazas.data ? <PointMap points={points} center={[81.5, 25]} zoom={5} label="Map of car traffic change in February 2025" /> : <Pending of={[plazas]} />}
        <div className="legend">
          <span><i style={{ background: "var(--pos)" }} />up more than 15%</span>
          <span><i style={{ background: "var(--mid)" }} />within 15%</span>
          <span><i style={{ background: "var(--neg)" }} />down more than 15%</span>
        </div>
      </Card>
      <div className="grid">
        <Card title="By vehicle class, within 100 km" text="Heavy trucks fell while cars rose, which fits diversions and entry limits. The counts alone cannot confirm that reason.">
          <Table rows={k.main} columns={[{ key: "vehicle", name: "Class", show: (r) => VEHICLES[r.vehicle] }, { key: "month", name: "Month", show: (r) => <span className="keep">{r.month}</span> },
            { key: "e", name: "Change", n: true, show: (r) => pct(rel(r.estimate)) }, { key: "ci", name: "95% range", n: true, show: range }, { key: "p", name: "p", n: true, show: (r) => pval(r.p_value) }]} />
        </Card>
        <Card title="Would this method find an effect anywhere?" text="The same calculation for February in years without a Maha Kumbh should find nothing.">
          <Table rows={k.placebo_years} columns={[{ key: "year", name: "February of" }, { key: "e", name: "Change", n: true, show: (r) => pct(rel(r.estimate)) },
            { key: "ci", name: "95% range", n: true, show: range }, { key: "p", name: "p", n: true, show: (r) => pval(r.p_value) }]} />
        </Card>
      </div>
    </>
  );
}

function England({ e }: { e: Row }) {
  const pooled = e.pooled.filter((r: Row) => r.weeks === 4).sort((a: Row, b: Row) => a.estimate - b.estimate);
  const build = useMemo(() => (color: C) => ({
    data: [{
      x: pooled.map((r: Row) => 100 * rel(r.estimate)), y: pooled.map((r: Row) => r.event_name), type: "scatter" as const, mode: "markers" as const,
      marker: { size: 10, color: color("s1") }, name: "Traffic change",
      error_x: { type: "data" as const, symmetric: false, thickness: 2, width: 0, color: color("s1"),
        array: pooled.map((r: Row) => 100 * (rel(r.hi95) - rel(r.estimate))), arrayminus: pooled.map((r: Row) => 100 * (rel(r.estimate) - rel(r.lo95))) },
      hovertemplate: "%{x:+.1f}%<extra></extra>",
    }],
    layout: { hovermode: "closest" as const, xaxis: { title: { text: "Change in vehicles on event days, %" }, zeroline: true, zerolinecolor: color("muted") }, yaxis: { gridcolor: "transparent" } },
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }), [e]);
  return (
    <Card title="Events in England: only the Grand Prix clearly changed counts" text="Average of four yearly editions, against the same weekdays in nearby weeks and sensors near other venues. At Silverstone both counts and speed fell, so the roads carried fewer vehicles because they were congested or restricted. It does not mean fewer people travelled.">
      <Chart build={build} height={330} label="Traffic change by event" table={{ rows: pooled, columns: [
        { key: "event_name", name: "Event" }, { key: "e", name: "Vehicles", n: true, show: (r) => pct(rel(r.estimate), 1) }, { key: "ci", name: "95% range", n: true, show: range },
        { key: "p", name: "Adjusted p", n: true, show: (r) => pval(r.p_bh) }, { key: "s", name: "Speed", n: true, show: (r) => pct(rel(r.speed_estimate), 1) }, { key: "sp", name: "Adjusted p, speed", n: true, show: (r) => pval(r.speed_p_bh) }] }} />
    </Card>
  );
}

export default function Impact() {
  const k = useApi<Row>("/api/results/exp3_kumbh");
  const e = useApi<Row>("/api/results/exp3_england");
  const f = useApi<Row>("/api/results/exp3_festivals");
  const r = useApi<Row>("/api/results/exp4_resolution");
  return (
    <>
      <h1>Event impact</h1>
      <p className="lead">How far traffic moved from its best available counterfactual, and how often chance alone would do the same.</p>
      {k.data ? <Kumbh k={k.data} /> : <Pending of={[k]} />}
      {f.data ? (
        <Card title="Diwali and Eid: monthly counts cannot show an effect" text="Cars at plazas that reported every month. These dates move between calendar months, which is the only thing that makes an estimate possible. Absence of evidence here is not evidence of no effect: a few days disappear in a monthly total.">
          <Table rows={f.data.windows.filter((w: Row) => w.pass_break)} columns={[{ key: "festival", name: "Festival" },
            { key: "w", name: "Window", show: (w) => `${w.days_before} days before to ${w.days_after} after` },
            { key: "e", name: "Change", n: true, show: (w) => pct(rel(w.estimate), 1) }, { key: "p", name: "p", n: true, show: (w) => pval(w.p_value) }]} />
        </Card>
      ) : <Pending of={[f]} />}
      {e.data ? <England e={e.data} /> : <Pending of={[e]} />}
      {r.data ? (
        <Card title="What coarser data hide" text="The same English events, estimated from daily, weekly and monthly totals. Only daily counts show the Grand Prix. The last row compares with the same month of other years, which held the event too, so that comparison cancels it.">
          <Table rows={r.data.summary} columns={[{ key: "resolution", name: "Totals by" }, { key: "events", name: "Events", n: true },
            { key: "detected_5pct", name: "Found at p < 0.05", n: true }, { key: "a", name: "Typical change", n: true, show: (x) => pct(rel(x.median_abs_effect), 1) },
            { key: "s", name: "Change divided by noise", n: true, show: (x) => num(x.median_signal_to_noise, 2) }]} />
        </Card>
      ) : <Pending of={[r]} />}
    </>
  );
}

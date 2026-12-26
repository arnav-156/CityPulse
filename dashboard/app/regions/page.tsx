"use client";
import { useMemo, useState } from "react";
import { Card, Chart, Pending, type Row, Table, Tile, num, pct, useApi } from "@/lib/ui";

const CLASSES: Record<string, string> = { car: "Cars, jeeps, vans", lcv: "Light commercial", bus_truck: "Buses and 2-axle trucks", axle3: "3-axle trucks", axle4_6: "4 to 6-axle trucks", oversize: "Oversize" };

export default function Regions() {
  const regions = useApi<string[]>("/api/regions");
  const [chosen, setRegion] = useState("");
  const region = chosen || regions.data?.[0];
  const report = useApi<Row>(region ? `/api/regions/${encodeURIComponent(region)}/report` : null);
  const r = report.data;
  const build = useMemo(() => (color: (n: string) => string) => ({
    data: [{ x: r?.monthly.map((m: Row) => m.month), y: r?.monthly.map((m: Row) => m.vehicles / 1e6), type: "scatter" as const, mode: "lines" as const, line: { width: 2, color: color("s1") }, name: "Vehicles", hovertemplate: "%{y:.2f} million" }],
    layout: { showlegend: false, yaxis: { title: { text: "Million a month" }, rangemode: "tozero" as const } },
  }), [r]);
  const movers = [{ key: "plaza", name: "Plaza" }, { key: "change", name: "Change", n: true, show: (m: Row) => pct(m.change) }, { key: "latest", name: "Latest month", n: true, show: (m: Row) => num(m.latest) }];
  return (
    <>
      <h1>Regional intelligence report</h1>
      <p className="lead">Toll traffic by NHAI regional office, from IHMCL&apos;s monthly FASTag reports.</p>
      <div className="controls">
        <label>Regional office
          <select value={region ?? ""} onChange={(e) => setRegion(e.target.value)}>
            {regions.data?.map((n) => <option key={n}>{n}</option>)}
          </select>
        </label>
        <button onClick={() => print()}>Print or save as PDF</button>
      </div>
      {!r ? <Pending of={[regions, report]} /> : (
        <>
          <div className="tiles">
            <Tile value={r.change == null ? "–" : pct(r.change, 1)} label={`traffic in ${r.latest_month} against ${r.compared_with}, same ${r.plazas_compared} plazas`} />
            <Tile value={num(r.plazas_latest)} label={`plazas reporting in ${r.latest_month}`} />
            <Tile value={`${num(r.class_share.car * 100)}%`} label="of vehicles are cars, jeeps or vans" />
          </div>
          <Card title="Monthly traffic" text={r.plazas_in_every_month ? `The ${r.plazas_in_every_month} plazas that reported every month since January 2022.` : "No plaza here reported in every month, so no comparable long series exists."}>
            {r.plazas_in_every_month > 0 && <Chart build={build} label={`Monthly toll traffic, ${r.region}`} table={{ rows: r.monthly, columns: [{ key: "month", name: "Month" }, { key: "vehicles", name: "Vehicles", n: true, show: (m) => num(m.vehicles) }] }} />}
          </Card>
          <div className="grid">
            <Card title="Largest rises"><Table rows={r.largest_rises} columns={movers} /></Card>
            <Card title="Largest falls"><Table rows={r.largest_falls} columns={movers} /></Card>
          </div>
          <Card title="Vehicle mix">
            <Table rows={Object.entries(r.class_share).map(([k, v]) => ({ k: CLASSES[k], v }))} columns={[{ key: "k", name: "Class" }, { key: "v", name: "Share", n: true, show: (m) => `${num(m.v * 100, 1)}%` }]} />
          </Card>
          <p className="note">
            {r.suspect_changes > 0 && `${r.suspect_changes} plazas more than doubled or halved in a year. Check for a closure, new road, or data error before reading this as demand. `}
            Monthly totals cannot show which days or hours changed, and a toll count is a passage, not a trip or a person.
          </p>
        </>
      )}
    </>
  );
}

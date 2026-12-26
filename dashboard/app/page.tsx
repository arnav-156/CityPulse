"use client";
import { useMemo, useState } from "react";
import PointMap from "@/lib/Map";
import { Card, Chart, Pending, type Row, Table, Tile, num, useApi } from "@/lib/ui";

const VIEWS = { india: { center: [80, 22.5], zoom: 3.7 }, england: { center: [-1.8, 52.2], zoom: 5.6 } } as const;

export default function Overview() {
  const o = useApi<Row>("/api/overview");
  const plazas = useApi("/api/plazas");
  const sites = useApi("/api/sites");
  const [where, setWhere] = useState<"india" | "england">("india");

  const points = useMemo(() => {
    const css = typeof window === "undefined" ? null : getComputedStyle(document.documentElement);
    const color = css?.getPropertyValue("--s1").trim() || "#257de0";
    return where === "india"
      ? (plazas.data ?? []).filter((p) => p.latest_total).map((p) => ({
          ...p, color, size: 2 + Math.sqrt(p.latest_total) / 260,
          text: `${p.plaza}\n${num(p.latest_total)} vehicles in the latest month`,
        }))
      : (sites.data ?? []).map((s) => ({
          ...s, color, size: 4 + Math.sqrt(s.mean_daily_volume) / 40,
          text: `Sensor ${s.site}, near ${s.venue}\n${num(s.mean_daily_volume)} vehicles a day\n${num(s.complete_share * 100)}% of hours recorded`,
        }));
  }, [where, plazas.data, sites.data]);

  const trend = useMemo(() => (color: (n: string) => string) => {
    const d = o.data?.daily ?? [];
    const line = (key: string, name: string, c: string) => ({
      x: d.map((r: Row) => r.month), y: d.map((r: Row) => r[key] / 1e6), name, type: "scatter" as const, mode: "lines" as const,
      line: { color: color(c), width: 2 }, hovertemplate: "%{y:.2f} million",
    });
    return { data: [line("cars", "Cars, jeeps, vans", "s1"), line("other", "All other vehicles", "s2")],
             layout: { yaxis: { title: { text: "Million a day" }, rangemode: "tozero" as const } } };
  }, [o.data]);

  if (!o.data) return <Pending of={[o]} />;
  const d = o.data;
  return (
    <>
      <h1>Mobility overview</h1>
      <p className="lead">
        Two public sources, kept separate: monthly toll counts from Indian national highways, and hourly road
        sensors in England near venues with yearly events.
      </p>
      <div className="tiles">
        <Tile value={num(d.vehicles_latest / 1e6)  + " million"} label={`FASTag toll transactions, ${d.latest_month}`} />
        <Tile value={num(d.plazas_latest)} label={`toll plazas reporting in ${d.latest_month}`} />
        <Tile value={num(d.sensors)} label="English road sensors, 2022 to 2025" />
        <Tile value={num(d.anomalies)} label={`anomalies in 2024–25, ${num(d.anomalies_explained)} with a possible explanation`} />
      </div>
      <Card title="Toll traffic per day" text={`Only the ${num(d.steady_plazas)} plazas that reported in all ${d.months} months, so new plazas cannot look like growth.`}>
        <Chart build={trend} label="Monthly toll traffic per day, cars and other vehicles" table={{ rows: d.daily, columns: [
          { key: "month", name: "Month" }, { key: "cars", name: "Cars a day", n: true, show: (r) => num(r.cars) },
          { key: "other", name: "Others a day", n: true, show: (r) => num(r.other) }] }} />
      </Card>
      <Card title="Where the data come from" text="Circle area grows with traffic. Toll plazas without a confident coordinate match are left out.">
        <div className="controls">
          <label>Area
            <select value={where} onChange={(e) => setWhere(e.target.value as "india" | "england")}>
              <option value="india">India: toll plazas, monthly</option>
              <option value="england">England: road sensors, hourly</option>
            </select>
          </label>
        </div>
        {(where === "india" ? plazas : sites).data ? (
          <PointMap key={where} points={points} center={[...VIEWS[where].center]} zoom={VIEWS[where].zoom} label={`Map of data locations, ${where}`} />
        ) : <Pending of={[plazas, sites]} />}
        <details>
          <summary>Show the numbers</summary>
          {where === "india"
            ? <Table rows={plazas.data ?? []} columns={[{ key: "plaza", name: "Plaza" }, { key: "ro", name: "Regional office" }, { key: "latest_total", name: "Vehicles, latest month", n: true, show: (r) => num(r.latest_total) }]} />
            : <Table rows={sites.data ?? []} columns={[{ key: "site", name: "Sensor" }, { key: "venue", name: "Near" }, { key: "description", name: "Road" }, { key: "mean_daily_volume", name: "Vehicles a day", n: true, show: (r) => num(r.mean_daily_volume) }]} />}
        </details>
      </Card>
    </>
  );
}

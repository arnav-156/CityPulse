"use client";
import type { Data, Layout } from "plotly.js";
import { type ReactNode, useEffect, useRef, useState } from "react";

export type Row = Record<string, any>;

/** Fetch JSON; `path` null means "not yet". Stale answers are dropped. */
export function useApi<T = Row[]>(path: string | null) {
  const [state, set] = useState<{ path?: string; data?: T; error?: string }>({});
  useEffect(() => {
    if (!path) return;
    const stop = new AbortController();
    fetch(path, { signal: stop.signal })
      .then(async (r) => {
        if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail ?? `HTTP ${r.status}`);
        return r.json();
      })
      .then((data) => set({ path, data }))
      .catch((e) => e.name !== "AbortError" && set({ path, error: String(e.message ?? e) }));
    return () => stop.abort();
  }, [path]);
  return state.path === path ? state : {};
}

export const num = (x: number | null | undefined, digits = 0) =>
  x == null ? "–" : x.toLocaleString("en-GB", { maximumFractionDigits: digits, minimumFractionDigits: digits });
export const pct = (x: number | null | undefined, digits = 0) =>
  x == null ? "–" : `${x > 0 ? "+" : ""}${num(x * 100, digits)}%`;
/** Log change to relative change. */
export const rel = (x: number) => Math.exp(x) - 1;
export const pval = (p: number | null | undefined) => (p == null ? "–" : p < 0.001 ? "<0.001" : p.toFixed(3));

export function Pending({ of }: { of: { error?: string }[] }) {
  const error = of.find((s) => s.error)?.error;
  return error ? (
    <p role="alert">Could not load data: {error}. Is the API running on port 8000?</p>
  ) : (
    <p role="status">Loading…</p>
  );
}

export function Card({ title, children, text }: { title: string; text?: ReactNode; children: ReactNode }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      {text && <p>{text}</p>}
      {children}
    </section>
  );
}

export function Tile({ value, label }: { value: string; label: string }) {
  return (
    <div className="card">
      <b>{value}</b>
      <span>{label}</span>
    </div>
  );
}

export type Column = { key: string; name: string; show?: (r: Row) => ReactNode; n?: boolean };

export function Table({ rows, columns, picked, onPick }: {
  rows: Row[]; columns: Column[]; picked?: (r: Row) => boolean; onPick?: (r: Row) => void;
}) {
  return (
    <div className="scroll" tabIndex={0}>
      <table>
        <thead>
          <tr>{columns.map((c) => <th key={c.key} className={c.n ? "n" : ""}>{c.name}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className={picked?.(r) ? "picked" : ""}>
              {columns.map((c, j) => {
                const v = c.show ? c.show(r) : (r[c.key] ?? "–");
                return (
                  <td key={c.key} className={c.n ? "n" : ""}>
                    {j === 0 && onPick ? <button onClick={() => onPick(r)}>{v}</button> : v}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

type Build = (color: (name: string) => string) => { data: Data[]; layout?: Partial<Layout> };

/** Plotly chart themed from CSS variables, with its numbers in a table underneath. */
export function Chart({ build, label, height = 320, table }: {
  build: Build; label: string; height?: number; table?: { rows: Row[]; columns: Column[] };
}) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = box.current!;
    const dark = matchMedia("(prefers-color-scheme: dark)");
    let plotly: typeof import("plotly.js") | undefined;
    let gone = false;
    const draw = () => {
      if (!plotly || gone) return;
      const css = getComputedStyle(document.documentElement);
      const color = (name: string) => css.getPropertyValue(`--${name}`).trim();
      const { data, layout = {} } = build(color);
      const axis = { gridcolor: color("line"), linecolor: color("line"), zerolinecolor: color("line"), automargin: true };
      plotly.react(el, data, {
        height, margin: { l: 50, r: 16, t: 10, b: 40 },
        paper_bgcolor: "transparent", plot_bgcolor: "transparent",
        font: { family: "system-ui, 'Segoe UI', sans-serif", size: 12, color: color("muted") },
        hovermode: "x unified", hoverlabel: { bgcolor: color("surface"), font: { color: color("text") } },
        legend: { orientation: "h", y: 1.12, x: 0 },
        ...layout,
        xaxis: { ...axis, ...layout.xaxis }, yaxis: { ...axis, ...layout.yaxis },
      }, { responsive: true, displayModeBar: false });
    };
    import("plotly.js-basic-dist-min").then((m) => { plotly = (m as any).default ?? m; draw(); });
    dark.addEventListener("change", draw);
    return () => { gone = true; dark.removeEventListener("change", draw); };
  }, [build, height]);
  return (
    <>
      <div ref={box} role="img" aria-label={label} style={{ minHeight: height }} />
      {table && (
        <details>
          <summary>Show the numbers</summary>
          <Table {...table} />
        </details>
      )}
    </>
  );
}

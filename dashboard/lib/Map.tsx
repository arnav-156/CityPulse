"use client";
import { type ExpressionSpecification, Map as GlMap, NavigationControl, Popup, setWorkerUrl } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import type { Row } from "./ui";

// The bundler does not serve the library's worker file, so `npm run worker` copies it to public/.
setWorkerUrl("/maplibre-gl-worker.mjs");

// OpenFreeMap: free vector tiles, no key. Data: OpenStreetMap contributors.
const STYLE = (dark: boolean) => `https://tiles.openfreemap.org/styles/${dark ? "dark" : "positron"}`;

/** Points need `longitude`, `latitude`, `color`, `size` and plain `text` for the popup. */
export default function PointMap({ points, center, zoom, label, onPick }: {
  points: Row[]; center: [number, number]; zoom: number; label: string; onPick?: (r: Row) => void;
}) {
  const box = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let map: GlMap;
    try {
      map = new GlMap({
        container: box.current!, center, zoom, cooperativeGestures: true,
        style: STYLE(matchMedia("(prefers-color-scheme: dark)").matches),
      });
    } catch {
      setFailed(true); // no WebGL
      return;
    }
    map.addControl(new NavigationControl({ showCompass: false }));
    const popup = new Popup({ closeButton: false, closeOnClick: false, offset: 8 });
    map.on("load", () => {
      map.addSource("points", {
        type: "geojson",
        data: {
          type: "FeatureCollection",
          features: points.map((p, i) => ({
            type: "Feature", id: i, geometry: { type: "Point", coordinates: [p.longitude, p.latitude] },
            properties: { i, color: p.color, size: p.size },
          })),
        },
      });
      map.addLayer({
        id: "points", type: "circle", source: "points",
        paint: {
          "circle-color": ["get", "color"] as ExpressionSpecification,
          "circle-radius": ["get", "size"] as ExpressionSpecification,
          "circle-opacity": 0.85, "circle-stroke-width": 1, "circle-stroke-color": "#ffffff",
        },
      });
      map.on("mousemove", "points", (e) => {
        const p = points[e.features![0].properties.i];
        map.getCanvas().style.cursor = "pointer";
        const div = document.createElement("div");
        div.style.whiteSpace = "pre-line";
        div.textContent = p.text;
        popup.setLngLat([p.longitude, p.latitude]).setDOMContent(div).addTo(map);
      });
      map.on("mouseleave", "points", () => { map.getCanvas().style.cursor = ""; popup.remove(); });
      map.on("click", "points", (e) => onPick?.(points[e.features![0].properties.i]));
    });
    return () => map.remove();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [points]);
  return failed ? <p>This browser cannot draw the map (WebGL is off). The table has the same data.</p>
    : <div ref={box} className="map" role="region" aria-label={label} />;
}

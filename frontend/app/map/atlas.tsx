"use client";
import { useEffect, useRef, useState } from "react";
import type { Boundaries } from "../types";
import type { Map as GLMap } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import generated from "./generated.json";

const display = generated as { sourceDigest: string; url: string } | null;

async function loadBoundaries(digest: string | null, signal: AbortSignal) {
  if (display && display.sourceDigest === digest) {
    try {
      const res = await fetch(display.url, { signal, cache: "force-cache" });
      if (res.ok) {
        const value = await res.json();
        if (value.sourceDigest === digest && complete(value)) return value;
      }
    } catch (error) {
      if (signal.aborted) throw error;
    }
  }
  const res = await fetch("/api/boundaries", { signal });
  return res.ok ? res.json() : null;
}

function complete(value: Boundaries | null): value is Boundaries {
  return value?.features?.length === 93 &&
    new Set(value.features.map(f => f.properties.name)).size === 93;
}

type Options = {
  boundaryDigest: string | null;
  focus?: string;
  onSelect?: (name: string) => void;
  colours?: Record<string, string>;
  onReady?: (ready: boolean) => void;
};
type WindowBox = [number, number, number, number];
function districtExtent(data: Boundaries, name?: string): WindowBox {
  const box: WindowBox = [180, 90, -180, -90];
  for (const f of data.features) {
    if (name && f.properties.name !== name) continue;
    const g = f.geometry;
    const points =
      g.type === "Polygon" ? g.coordinates.flat() : g.coordinates.flat(2);
    for (const [x, y] of points) {
      box[0] = Math.min(box[0], x);
      box[1] = Math.min(box[1], y);
      box[2] = Math.max(box[2], x);
      box[3] = Math.max(box[3], y);
    }
  }
  return box;
}
function View({
  data,
  title,
  inset,
  focus,
  onSelect,
  colours,
}: Options & { data: Boundaries; title: string; inset?: WindowBox }) {
  const ref = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<GLMap>();
  const [failed, fail] = useState(false);
  useEffect(() => {
    let disposed = false;
    let view: GLMap | undefined;
    import("maplibre-gl")
      .then((gl) => {
        if (!ref.current || disposed) return;
        gl.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");
        const canvas = new gl.Map({
          container: ref.current,
          style: { version: 8, sources: {}, layers: [] },
          scrollZoom: false,
          renderWorldCopies: false,
        });
        view = canvas;
        canvas
          .getCanvas()
          .setAttribute("aria-label", title + " electorate boundaries");
        canvas.addControl(new gl.NavigationControl({ showCompass: false }));
        canvas.on("error", (e) => {
          console.error("Map rendering failed",e.error.message);
          if (!disposed) fail(true);
        });
        canvas.once("load", () => {
          if (disposed) return;
          canvas.addSource("districts", {
            type: "geojson",
            data,
            promoteId: "name",
          });
          canvas.addLayer({
            id: "seats",
            type: "fill",
            source: "districts",
            paint: { "fill-color": ["coalesce", ["feature-state", "colour"], "#ebeef0"] },
          });
          canvas.addLayer({
            id: "outlines",
            type: "line",
            source: "districts",
            paint: {
              "line-color": "#182635",
              "line-width": ["case", ["boolean", ["feature-state", "selected"], false], 3, 0.65],
            },
          });
          if (onSelect)
            canvas.on("click", "seats", (e) => {
              const name = e.features?.[0]?.properties.name;
              if (name) onSelect(name);
            });
          setMap(canvas);
        });
      })
      .catch(() => {
        if (!disposed) fail(true);
      });
    return () => {
      disposed = true;
      view?.remove();
    };
  }, [data, onSelect]);
  useEffect(() => {
    if (!map) return;
    for (const { properties: { name } } of data.features) {
      map.setFeatureState({ source: "districts", id: name }, {
        selected: name === focus,
        colour: colours?.[name] ?? (name === focus ? "#007777" : "#ebeef0"),
      });
    }
  }, [map, data, colours, focus]);
  useEffect(() => {
    if (map)
      map.fitBounds(inset ?? districtExtent(data, focus), {
        padding: 16,
        duration: 0,
      });
  }, [map, data, focus, inset]);
  return (
    <figure className="min-w-0">
      <figcaption className="font-bold">{title}</figcaption>
      {failed && <p>Map unavailable in this browser. Use the text view.</p>}
      <div
        ref={ref}
        hidden={failed}
        className={
          "bg-wash " + (inset ? "h-56" : onSelect ? "h-[30rem]" : "h-72")
        }
      />
    </figure>
  );
}
const metro: WindowBox = [150.55, -34.18, 151.4, -33.5],
  inner: WindowBox = [151.03, -33.99, 151.31, -33.76];
export default function Atlas(props: Options) {
  const [data, set] = useState<Boundaries | null>();
  useEffect(() => {
    props.onReady?.(!!data);
  }, [props.onReady, data]);
  useEffect(() => {
    const request = new AbortController();
    set(undefined);
    loadBoundaries(props.boundaryDigest, request.signal)
      .then((value) => {
        if (!request.signal.aborted) set(complete(value) ? value : null);
      })
      .catch(() => {
        if (!request.signal.aborted) set(null);
      });
    return () => request.abort();
  }, [props.boundaryDigest]);
  return (
    <div id="atlas" className="scroll-mt-24">
      {!data ? (
        <div className="panel bg-wash" role="status">
          {data === undefined
            ? "Loading boundaries…"
            : "Map unavailable. A complete set of verified 2027 electoral boundaries is required."}
        </div>
      ) : (
        <>
          <div
            className={
              props.onSelect ? "grid gap-4 lg:grid-cols-[2fr_1fr]" : ""
            }
          >
            <View
              {...props}
              title={props.focus || "New South Wales"}
              data={data}
            />
            {props.onSelect && (
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-1">
                <View
                  {...props}
                  title="Sydney metropolitan area"
                  inset={metro}
                  data={data}
                />
                <View
                  {...props}
                  title="Inner Sydney"
                  inset={inner}
                  data={data}
                />
              </div>
            )}
          </div>
          <small>
            2021 redistribution, first used in 2023. Boundaries © State of New South Wales through the NSW Electoral Commission, 2018.{" "}
            <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
            {" "}Adapted for display. <a href="/api/boundaries">District boundaries (GeoJSON)</a>
          </small>
        </>
      )}
    </div>
  );
}

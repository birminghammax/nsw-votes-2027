"use client";
import { useState } from "react";
import Atlas from "./atlas";
import {
  baseline,
  href,
  incumbent,
  leading,
  partyColour,
  percent,
} from "../electorates/seat";
import type { Data } from "../types";

const layers = [
  "Incumbent",
  "2023 winner",
  "Forecast winner",
  "Flip probability",
  "Margin",
  "Swing",
  "Primary vote",
  "Uncertainty",
  "Competitiveness",
  "Evidence quality",
];
function shade(value: number | null | undefined, scale = 1) {
  if (value == null) return null;
  const strength = Math.min(Math.abs(value) / scale, 1);
  return (
    "hsl(" + (value < 0 ? 27 : 188) + ", 65%, " + (92 - 63 * strength) + "%)"
  );
}
export default function Explorer({
  districts,
  forecast,
  boundaryDigest,
  resultsOnly = false,
}: Pick<Data, "districts" | "forecast" | "boundaryDigest"> & { resultsOnly?: boolean }) {
  const [layer, setLayer] = useState(() =>
    resultsOnly || (!districts.some(incumbent) && districts.some(baseline)) ? 1 : 0,
  );
  const [term, setTerm] = useState("");
  const [choice, choose] = useState("");
  const [focus, setFocus] = useState("");
  const [ready, setReady] = useState(false);
  const parties = Array.from(
    new Set(
      Object.values(forecast?.seats ?? {}).flatMap((s) =>
        Object.keys(s.primary ?? {}),
      ),
    ),
  ).sort();
  const party = choice || parties[0];
  const rows = districts.map((d) => {
    const candidate =
      layer === 0
        ? incumbent(d)
        : baseline(d)?.candidates.find((c) => c.elected);
    const seat = forecast?.seats[d.name];
    const top = leading(seat?.win);
    const value = [
      null,
      null,
      null,
      seat?.flip,
      seat?.margin,
      seat?.swing,
      seat?.primary?.[party],
      seat?.uncertainty,
      top?.gap == null ? null : 1 - top.gap,
    ][layer];
    let colour = shade(value, layer === 4 || layer === 5 ? 0.25 : 1);
    let label =
      value == null
        ? null
        : percent(value, layer === 4 || layer === 5 ? " pp" : "%");
    if (layer < 2) {
      colour = candidate?.party ? partyColour(candidate.party) : null;
      label = candidate
        ? [candidate.name, candidate.party].filter(Boolean).join(" · ")
        : null;
    } else if (layer === 2) {
      colour = top ? partyColour(top.party) : null;
      label = top ? top.party + " · " + percent(top.value) : null;
    } else if (layer === 9) {
      label = seat?.evidence ?? null;
      colour = label
        ? ((
            { high: "#005057", medium: "#5da9ac", low: "#c9e8e6" } as Record<
              string,
              string
            >
          )[label.toLowerCase()] ?? "#9287b8")
        : null;
    }
    return { ...d, label, colour: colour ?? "#ebeef0" };
  });
  const query = term.toLowerCase().trim();
  const filtered = rows.filter(
    (d) =>
      d.name.toLowerCase().includes(query) ||
      d.places.some(
        (p) =>
          p.suburb.toLowerCase().includes(query) ||
          p.postcode.startsWith(query),
      ),
  );
  const active = rows.find((d) => d.name === focus);
  return (
    <>
      <div className="flex gap-4 flex-wrap mb-4">
        {!resultsOnly && <label>
          Map layer
          <select
            className="block"
            value={layer}
            onChange={(e) => setLayer(+e.target.value)}
          >
            {layers.map((v, i) => (
              <option key={v} value={i}>
                {v}
              </option>
            ))}
          </select>
        </label>}
        {layer === 6 && (
          <label>
            Party
            <select
              className="block"
              disabled={!party}
              value={party ?? ""}
              onChange={(e) => choose(e.target.value)}
            >
              {parties.length ? (
                parties.map((p) => <option key={p}>{p}</option>)
              ) : (
                <option value="">Unavailable</option>
              )}
            </select>
          </label>
        )}
        <label>
          Electorate, suburb or postcode
          <input
            className="block w-full"
            type="search"
            value={term}
            onChange={(e) => {
              setTerm(e.target.value);
              setFocus("");
            }}
          />
        </label>
      </div>
      {layer >= 2 && (
        <p>
          Election-day forecast ·{" "}
          {forecast?.published_at.slice(0, 10) ?? "No publication"}.{" "}
          {layer === 8 &&
            "Competitiveness equals 100% minus the gap between the top two win probabilities."}
        </p>
      )}
      {!rows.some((d) => d.places.length) && (
        <p>
          Only electorate names are searchable until locality matches are
          verified.
        </p>
      )}
      <p role="status">
        {filtered.length} districts found.{" "}
        {query &&
          filtered.length > 1 &&
          "A suburb or postcode may span districts. Check your address before choosing."}
      </p>
      {active && (
        <div className="p-3 bg-wash mb-4" aria-live="polite">
          <a href={href(active.name)}>{active.name}</a> ·{" "}
          {active.label ?? "Unavailable"}{" "}
          <button onClick={() => setFocus("")}>Show NSW</button>
        </div>
      )}
      <Atlas
        boundaryDigest={boundaryDigest}
        onReady={setReady}
        focus={focus}
        onSelect={setFocus}
        colours={Object.fromEntries(rows.map((d) => [d.name, d.colour]))}
      />
      <p className="text-sm mt-3">
        Pale grey indicates missing data.{" "}
        {layer >= 3 && layer <= 8
          ? "Darker shades indicate larger values. " +
            (layer === 5 ? "Orange indicates negative swings." : "")
          : layer === 9
            ? "Dark teal indicates high evidence, mid teal medium, light teal low and purple other assessments."
            : "Party colours are shown alongside each label below."}
      </p>
      <h2>{layers[layer]} by electorate</h2>
      <div className="grid gap-x-6 md:grid-cols-2">
        {filtered.map((d) => (
          <div
            key={d.name}
            className="flex items-center gap-3 py-2 border-t border-rule"
          >
            <span
              aria-hidden
              className="size-4 shrink-0 rounded-full border border-rule"
              style={{ background: d.colour }}
            />
            <a href={href(d.name)}>{d.name}</a>
            <span className="text-sm text-right ml-auto">
              {d.label ?? "Unavailable"}
            </span>
            {ready && (
              <button
                aria-label={"Locate " + d.name}
                onClick={() => {
                  setFocus(d.name);
                  document.getElementById("atlas")?.scrollIntoView();
                }}
              >
                Locate
              </button>
            )}
          </div>
        ))}
      </div>
    </>
  );
}

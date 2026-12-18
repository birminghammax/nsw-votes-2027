import { useEffect, useMemo, useState } from "react";
import { geoIdentity, geoPath } from "d3";
import { type Matrix, type Study, blocs, N } from "./contract";
import { pc, delta, colours, leaders, checkedJSON } from "./format";

type Shape = { name: string; path: string };
function useShapes(d: Study) {
  const [paths, set] = useState<Shape[] | null>(),
    [attempt, retry] = useState(0);
  useEffect(() => {
    const abort = new AbortController();
    async function load() {
      const geo = await checkedJSON(
        await fetch("/maplibre/districts-" + d.geometry + ".geojson", {
          signal: abort.signal,
        }),
        d.geometry,
      );
      const project = geoIdentity()
        .reflectY(true)
        .fitExtent(
          [
            [8, 8],
            [592, 423],
          ],
          geo,
        );
      const path = geoPath(project);
      const result = d.districts.map(({ name }) => {
        const f = geo.features.find(
          (f: { properties: { name: string } }) => f.properties.name === name,
        );
        const p = path(f);
        if (!p) throw Error();
        return { name, path: p };
      });
      if (!abort.signal.aborted) set(result);
    }
    load().catch(() => {
      if (!abort.signal.aborted) set(null);
    });
    return () => abort.abort();
  }, [attempt, d]);
  return {
    paths,
    reload: () => {
      set(undefined);
      retry(attempt + 1);
    },
  };
}
const nameOf = (v: number[]) =>
  leaders(v)
    .map((i) => blocs[i])
    .join(" / ") + (leaders(v).length > 1 ? " (tie)" : "");
const winner = (v: number[]) => nameOf(v) + " · " + pc(Math.max(...v) / N);
const rate = (n: number) => pc(n / N, 3);
export default function Districts({
  d,
  a,
  b,
  pair,
  seat,
  select,
}: {
  d: Study;
  a: Matrix | null;
  b: Matrix;
  pair: number[] | null;
  seat?: string;
  select: (seat: string) => void;
}) {
  const { paths, reload } = useShapes(d);
  const [zoom, area] = useState(0),
    [hover, show] = useState<number>(),
    [term, find] = useState(""),
    [rank, sort] = useState("default"),
    [reverse, flip] = useState(false);
  const districts = d.districts;
  const list = useMemo(() => {
    const order = rank === "default" ? (pair ? "change" : "name") : rank;
    const value = (i: number) =>
      order === "name"
        ? 0
        : order === "entry"
          ? b.entry[i]
          : order === "change"
            ? (pair?.[i] ?? 0)
            : Math.max(...b.wins[i]);
    return districts
      .map((_, i) => i)
      .filter((i) =>
        districts[i].name.toLowerCase().includes(term.toLowerCase().trim()),
      )
      .sort((i, j) => (value(j) - value(i) || i - j) * (reverse ? -1 : 1));
  }, [term, rank, reverse, b, pair, districts]);
  const idx = districts.findIndex((x) => x.id === seat);
  const current = idx < 0 ? null : districts[idx];
  function pick(i: number) {
    select(districts[i].id);
    find("");
    show(undefined);
  }
  return (
    <section id="districts">
      <p className="eyebrow">Electoral map · 93 districts</p>
      <h2>Which seats change hands?</h2>
      <p>
        {pair
          ? "Ranked by how often the winning bloc changes between A and B in the same 50,000 paired runs. A switch in one direction can cancel a switch in the other when comparing win rates."
          : "Pin your settings and make a change to rank districts by sensitivity. The map shows the most frequent winning bloc under your settings."}
      </p>
      <div className="map-layout">
        <div>
          <div className="areas">
            {["Mainland", "Sydney", "Inner Sydney", "All NSW"].map((s, i) => (
              <button key={s} aria-pressed={zoom === i} onClick={() => area(i)}>
                {s}
              </button>
            ))}
          </div>
          <p className="fine">
            {pair ? "B · " : ""}Most frequent winning bloc
            {hover !== undefined &&
              " · " + districts[hover].name + " — " + winner(b.wins[hover])}
          </p>
          {paths ? (
            <svg
              className="district-map"
              role="img"
              aria-label="District winners. Search or use the district table for equivalent results."
              viewBox={
                [
                  "0 57 426 317",
                  "315 236 30 24",
                  "331 245 10 8",
                  "0 55 600 320",
                ][zoom]
              }
              onMouseLeave={() => show(undefined)}
            >
              {paths.map(({ name, path }, i) => {
                const ids = leaders(b.wins[i]);
                return (
                  <path
                    key={name}
                    fill={ids.length === 1 ? colours[ids[0]] : "#ede3b7"}
                    stroke="white"
                    vectorEffect="non-scaling-stroke"
                    strokeWidth={zoom ? 1.4 : 0.65}
                    d={path}
                    onClick={() => pick(i)}
                    onMouseEnter={() => show(i)}
                  >
                    <title>{name + " · " + winner(b.wins[i])}</title>
                  </path>
                );
              })}
              {[idx, hover].map((n, k) =>
                n != null && n >= 0 ? (
                  <path
                    key={k}
                    d={paths[n].path}
                    fill="none"
                    stroke="#182635"
                    strokeWidth={k ? 1.5 : 3}
                    vectorEffect="non-scaling-stroke"
                    pointerEvents="none"
                  />
                ) : null,
              )}
            </svg>
          ) : paths === null ? (
            <p role="alert">
              Map unavailable. All districts are in the table below.{" "}
              <button onClick={reload}>Retry map</button>
            </p>
          ) : (
            <p>Loading boundaries…</p>
          )}
          <div className="legend">
            {[...blocs, "Tie"].map((s, i) => (
              <span key={s}>
                <i
                  className="key"
                  style={{
                    background: colours[i] && i !== 6 ? colours[i] : "#ede3b7",
                  }}
                />
                {s}
              </span>
            ))}
          </div>
          <p className="fine">
            Simplified boundaries © State of New South Wales through NSW
            Electoral Commission, 2018.{" "}
            <a href="/sources">Changes and CC BY 4.0</a>
          </p>
        </div>
        <div className="detail" id="detail" tabIndex={-1}>
          <label>
            Find a district
            <input
              type="search"
              value={term}
              placeholder="Start typing a district name"
              onChange={(e) => find(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && list.length === 1) pick(list[0]);
                if (e.key === "Escape") find("");
              }}
            />
          </label>
          {term && (
            <div className="choices">
              <span role="status">{list.length} matches</span>
              {list.map((i) => (
                <button key={i} onClick={() => pick(i)}>
                  {districts[i].name}
                </button>
              ))}
            </div>
          )}
          {current ? (
            <>
              <h3 aria-live="polite">{current.name}</h3>
              <p>
                {a && (
                  <>
                    A · {winner(a.wins[idx])}
                    <br />B ·{" "}
                  </>
                )}
                {winner(b.wins[idx])}
                {pair && (
                  <>
                    <br />
                    <b>{rate(pair[idx])}</b> of pairs change winning bloc.
                  </>
                )}
              </p>
              <table>
                <caption className="sr-only">
                  Win frequencies in {current.name}
                </caption>
                <thead>
                  <tr>
                    <th>Winning bloc</th>
                    {a && <th>A</th>}
                    <th>{a ? "B" : "Wins"}</th>
                    {a && <th>Δ pp</th>}
                  </tr>
                </thead>
                <tbody>
                  {blocs.map((t, i) => {
                    const absent =
                      !current.present[i] || (i === 3 && !b.entry[idx]);
                    const prior =
                      !current.present[i] || (i === 3 && !a?.entry[idx]);
                    return (
                      <tr key={t}>
                        <th scope="row">{t}</th>
                        {a && (
                          <td>{prior ? "Absent" : rate(a.wins[idx][i])}</td>
                        )}
                        <td>{absent ? "Absent" : rate(b.wins[idx][i])}</td>
                        {a && (
                          <td>
                            {delta(
                              ((b.wins[idx][i] - a.wins[idx][i]) / N) * 100,
                              3,
                            )}
                          </td>
                        )}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <p className="fine">
                One Nation stands in{" "}
                {a ? rate(a.entry[idx]) + " of runs in A and " : ""}
                {rate(b.entry[idx])} of runs{a ? " in B" : ""}. Absent means no
                candidate in any run. Zero means no wins observed. Win rates
                combine candidates in the same bloc.
              </p>
              <a href={"/electorates/" + current.id}>2023 district profile →</a>
            </>
          ) : (
            <p>
              Choose a district on the map or in the table for all six win rates
              and One Nation coverage.
            </p>
          )}
        </div>
      </div>
      <div className="toolbar">
        <b>District table · {list.length} shown</b>
        <div>
          <label>
            Sort by{" "}
            <select value={rank} onChange={(e) => sort(e.target.value)}>
              <option value="default">
                {pair ? "Most changes" : "District name"}
              </option>
              {pair && <option value="name">District name</option>}
              <option value="wins">Top win rate</option>
              <option value="entry">One Nation entry</option>
            </select>
          </label>
          <button onClick={() => flip(!reverse)} aria-pressed={reverse}>
            Reverse order
          </button>
        </div>
      </div>
      <div
        className="scroll"
        role="region"
        tabIndex={0}
        aria-label="District results"
      >
        <table>
          <caption className="sr-only">
            Top bloc and win rate, One Nation standing frequency and paired
            changes
          </caption>
          <thead>
            <tr>
              <th>District</th>
              <th>Top bloc &amp; wins</th>
              <th>One Nation stands</th>
              {pair && <th>Changed bloc</th>}
            </tr>
          </thead>
          <tbody>
            {list.map((i) => (
              <tr key={i}>
                <th scope="row">
                  <button
                    onClick={() => {
                      pick(i);
                      document.getElementById("detail")?.focus();
                    }}
                  >
                    {districts[i].name}
                  </button>
                </th>
                <td>
                  {a && <small>A · {winner(a.wins[i])}</small>}
                  {a && "B · "}
                  {winner(b.wins[i])}
                </td>
                <td>
                  {a && <small>A · {rate(a.entry[i])}</small>}
                  {a && "B · "}
                  {rate(b.entry[i])}
                </td>
                {pair && <td>{rate(pair[i])}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

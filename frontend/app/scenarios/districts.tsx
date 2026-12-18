import { incumbents, unmatched } from "./incumbents";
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
const rate = (n: number) => pc(n / N);
export default function Districts({
  d,
  a,
  b,
  pair,
  field,
  pinnedField,
  seat,
  select,
}: {
  d: Study;
  a: Matrix | null;
  b: Matrix;
  pair: number[] | null;
  field: string;
  pinnedField?: string;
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
  const mp = current && incumbents[current.name];
  const summary = (i: number) => {
    const name = districts[i].name;
    return unmatched(name, field)
      ? incumbents[name].name + " not individually modelled"
      : winner(b.wins[i]);
  };
  function pick(i: number) {
    select(districts[i].id);
    find("");
    show(undefined);
    document.getElementById("detail")?.focus();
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
      <p className="caution">
        Hatching marks seats where the model does not recognise the sitting
        independent by name, including Barwon and Pittwater. Select a district
        to see the simulated results and what they leave out.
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
              " · " + districts[hover].name + " — " + summary(hover)}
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
              <defs>
                <pattern
                  id="unmatched"
                  width="5"
                  height="5"
                  patternUnits="userSpaceOnUse"
                  patternTransform={
                    "rotate(45) scale(" + [1, 0.08, 0.03, 1.3][zoom] + ")"
                  }
                >
                  <rect width="5" height="5" fill="#eef1f3" />
                  <line
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="5"
                    stroke="#586471"
                    strokeWidth="2"
                  />
                </pattern>
              </defs>
              {paths.map(({ name, path }, i) => {
                const ids = leaders(b.wins[i]);
                return (
                  <path
                    key={name}
                    fill={
                      unmatched(name, field)
                        ? "url(#unmatched)"
                        : ids.length === 1
                          ? colours[ids[0]]
                          : "#ede3b7"
                    }
                    stroke="white"
                    vectorEffect="non-scaling-stroke"
                    strokeWidth={zoom ? 1.4 : 0.65}
                    d={path}
                    onClick={() => pick(i)}
                    onMouseEnter={() => show(i)}
                  >
                    <title>{name + " · " + summary(i)}</title>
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
            <span>
              <i className="key hatch" />
              Sitting independent not recognised
            </span>
          </div>
          <p className="fine">
            2021 redistribution, first used in 2023. Simplified boundaries ©
            State of New South Wales through the NSW Electoral Commission, 2018.{" "}
            <a href="/sources">Changes and CC BY 4.0</a>
          </p>
        </div>
        <div
          className="detail"
          id="detail"
          tabIndex={-1}
          role="region"
          aria-label="District comparison"
        >
          <label>
            Find a district
            <input
              id="district-search"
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
          <span role="status" aria-atomic="true">
            {term
              ? list.length + " matches"
              : current
                ? current.name + " selected"
                : ""}
          </span>
          {term && (
            <div className="choices">
              {list.map((i) => (
                <button key={i} onClick={() => pick(i)}>
                  {districts[i].name}
                </button>
              ))}
            </div>
          )}
          {current ? (
            <>
              <h3>{current.name}</h3>
              {mp && (
                <div className="caution">
                  <b>{mp.name} · Sitting independent</b>
                  {current.name === "Barwon" && (
                    <p>
                      Reporting in October 2026 indicated that Butler intended
                      to stand again. Neither setting uses his 2023 win to model
                      him as a returning MP.
                    </p>
                  )}
                  {current.name === "Pittwater" && (
                    <p>
                      Scruby won the 2024 by-election. Neither setting accounts
                      for that win.
                    </p>
                  )}
                  <p>
                    {pinnedField && (
                      <>
                        A ·{" "}
                        {unmatched(current.name, pinnedField)
                          ? "Unnamed"
                          : "Past result used"}
                        <br />B ·{" "}
                      </>
                    )}
                    {unmatched(current.name, field)
                      ? "Unnamed"
                      : "Past result used"}
                    . These figures combine independents and do not estimate{" "}
                    {mp.name}’s personal chances.
                  </p>
                  <a href="/methodology">How sitting MPs are treated</a>
                </div>
              )}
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
                  <button onClick={() => pick(i)}>{districts[i].name}</button>
                </th>
                <td>
                  {a && (
                    <small>
                      A ·{" "}
                      {pinnedField &&
                        unmatched(districts[i].name, pinnedField) &&
                        "MP unnamed · "}
                      {winner(a.wins[i])}
                    </small>
                  )}
                  {unmatched(districts[i].name, field) && (
                    <small className="omission">
                      {a && "B · "}
                      {incumbents[districts[i].name].name} not individually
                      modelled
                    </small>
                  )}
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

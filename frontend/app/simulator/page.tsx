"use client";
import { useState, useEffect } from "react";
import { initial, groups, presets, decode, contest, change } from "./scenario";
export default function Simulator() {
  const [values, set] = useState(initial),
    [url, share] = useState("");
  const [canShare, allow] = useState(false);
  useEffect(()=>allow(!document.body.dataset.study),[]);
  useEffect(
    () => set(decode(new URLSearchParams(location.search).get("v"))),
    [],
  );
  function update(next: number[]) {
    set(next);
    share("");
    history.replaceState(null, "", "?v=" + next.join(","));
  }
  function slider(label: string, i: number) {
    return (
      <label key={label} className="block mb-2">
        {label}
        <b className="float-right">
          {values[i]}
          {i === 10 ? " pp" : "%"}
        </b>
        <input
          className="block w-full"
          type="range"
          aria-label={label}
          min={i === 10 ? -20 : 0}
          max={i === 10 ? 20 : 100}
          value={values[i]}
          onChange={(e) => update(change(values, i, +e.target.value))}
        />
      </label>
    );
  }
  return (
    <>
      <div className="demo illustration" role="note">DEMONSTRATION DATA — NOT A REAL ELECTION FORECAST.</div>
      <p className="eyebrow">Hypothetical scenario only</p>
      <h1>Election simulator</h1>
      <p>
        Test an assumed Labor–Coalition final pair. These illustrative settings
        describe no actual poll or seat. Moving one first preference
        redistributes the balance proportionally.
      </p>
      <div className="flex flex-wrap gap-3 items-center">
        <label>
          Preset{" "}
          <select
            value={
              Object.keys(presets).find(
                (k) => String(presets[k]) === String(values),
              ) ?? ""
            }
            onChange={(e) => update(presets[e.target.value])}
          >
            <option value="" disabled>
              Custom
            </option>
            {Object.keys(presets).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
        <button onClick={() => update(initial)}>Reset</button>
        {canShare&&<button
          onClick={() => {
            update(values);
            share(location.href);
          }}
        >
          Share scenario
        </button>}
      </div>
      {url && (
        <label>
          Copy this link{" "}
          <input
            className="w-full"
            readOnly
            onFocus={(e) => e.target.select()}
            value={url}
          />
        </label>
      )}
      <div className="grid gap-x-12 md:grid-cols-2">
        <section>
          <h2>
            Primary intentions · {values.slice(0, 7).reduce((a, b) => a + b)}%
          </h2>
          {groups.map(slider)}
        </section>
        <section>
          <h2>Preference assumptions</h2>
          {slider("Continuing preferences to Labor", 7)}
          {slider("Exhaustion among eliminated groups", 8)}
          {slider("Undecided voters to Labor", 9)}
          {slider("Regional swing to Labor", 10)}
          <div role="status" className="p-4 bg-wash">
            <h3>Hypothetical final pair</h3>
            {[0, values[10]].map((s, i) => {
              const { labor, exhausted } = contest(values, s);
              return (
                <div key={i}>
                  <strong>{i ? "Regional example" : "Statewide"}</strong>
                  {labor == null ? (
                    <p>No ballots continue.</p>
                  ) : (
                    <>
                      <div>
                        Labor {labor.toFixed(1)}% · Coalition{" "}
                        {(100 - labor).toFixed(1)}%
                      </div>
                      <div className="bg-coalition h-3 my-2">
                        <div
                          className="bg-labor h-full"
                          style={{ width: labor + "%" }}
                        />
                      </div>
                    </>
                  )}
                  {!i && <p>{exhausted.toFixed(1)}% of ballots exhaust.</p>}
                </div>
              );
            })}
          </div>
        </section>
      </div>
      <p>
        Both major groups split undecided voters and continuing transfers. The
        regional example shifts the statewide final share by the chosen
        percentage points, capped at 0–100%. This exercise cannot project seat
        counts or non-classic contests.
      </p>
      <a href="/preferences">Explore elimination order and exhaustion</a>
    </>
  );
}

"use client";
import { useState, useEffect, useMemo } from "react";
import type { DrawMatrix } from "../types";
import { pct } from "../forecast/shared";
type Matrix = Omit<DrawMatrix, "winners"> & { winners: Uint8Array };
import { condition } from "./condition";
type Seat = { name: string; holder: string | null };
export default function Paths({
  seats,
  id,
  draws,
}: {
  seats: Seat[];
  id?: string;
  draws?: number | null;
}) {
  const [group, setGroup] = useState("Labor"),
    [picks, setPicks] = useState<Record<string, boolean>>({});
  const [matrix, load] = useState<Matrix | null>(null),
    [error, fail] = useState(false);
  const [search, setSearch] = useState("");
  useEffect(() => {
    if (!id) return;
    const controller = new AbortController();
    fetch("/api/draws?id=" + id, { signal: controller.signal })
      .then(async (r) => {
        if (!r.ok) throw Error();
        const { districts, blocs, winners }: DrawMatrix = await r.json();
        const bytes = Uint8Array.from(atob(winners), (s) => s.charCodeAt(0));
        if (
          !draws ||
          bytes.length !== draws * 93 ||
          districts.length !== 93 ||
          !seats.every((s) => districts.includes(s.name)) ||
          bytes.some((x) => x >= blocs.length)
        )
          throw Error();
        load({ districts, blocs, winners: bytes });
      })
      .catch(() => {
        if (!controller.signal.aborted) fail(true);
      });
    return () => controller.abort();
  }, [id, draws, seats]);
  const result = useMemo(
    () => condition(matrix, group, picks),
    [matrix, group, picks],
  );
  const wins = Object.values(picks).filter(Boolean).length,
    losses = Object.keys(picks).length - wins;
  const ranked = seats.map(({ name, holder }) => {
    const p = result?.chances[name];
    const held = ["Liberal", "Nationals", "LIB", "NAT", "LNP"].includes(
      holder ?? "",
    )
      ? "Coalition"
      : holder === "ALP"
        ? "Labor"
        : holder;
    const won =
      picks[name] ?? (p == null || (p >= 0.4 && p <= 0.6) ? null : p > 0.6);
    const status =
      won == null
        ? p == null
          ? "Open"
          : "Competitive"
        : !held
          ? "No baseline"
          : won
            ? held === group
              ? "Retained"
              : "Gained"
            : held === group
              ? "Lost"
              : "Outside group";
    return { name, p, status };
  });
  return (
    <>
      <div className="flex flex-wrap gap-3">
        {["Labor", "Coalition"].map((g) => (
          <button
            key={g}
            aria-pressed={group === g}
            onClick={() => {
              setGroup(g);
              setPicks({});
            }}
          >
            {g}
          </button>
        ))}
        <button onClick={() => setPicks({})}>Reset choices</button>
      </div>
      <div className="my-5 p-5 bg-wash" role="status">
        <strong>
          {group} · {wins} assumed wins · {losses} assumed losses
        </strong>
        <div>
          {wins >= 47
            ? "Majority secured by your assumptions"
            : losses >= 47
              ? "Majority ruled out by your assumptions"
              : 47 -
                wins +
                " more wins needed from " +
                (93 - wins - losses) +
                " open seats"}
        </div>
        {!id || error
          ? "Seat arithmetic only. Published joint simulations are unavailable."
          : !matrix
            ? "Loading simulations…"
            : !result
              ? "Group unavailable"
              : !result.matches
                ? "No simulations match. Remove a condition to widen the sample."
                : pct(result.majorities / result.matches) +
                  " chance of a majority across " +
                  result.matches.toLocaleString("en-AU") +
                  " matching simulations."}
      </div>
      <p>
        Seat changes compare your choices or the more likely result with 2023
        where known. Unassigned seats with a 40–60% chance of a win are
        competitive. Select the same choice again to clear it.
      </p>
      <label>
        Filter by district or status{" "}
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </label>
      <div className="grid md:grid-cols-2 gap-x-8 mt-5">
        {ranked
          .filter((r) =>
            (r.name + " " + r.status)
              .toLowerCase()
              .includes(search.toLowerCase()),
          )
          .map(({ name, status, p }) => (
            <div
              className="flex flex-wrap items-center justify-between border-b border-rule gap-2 py-3"
              key={name}
            >
              <div>
                <strong>{name}</strong>
                <div>
                  {status}
                  {p != null && " · " + pct(p)}
                </div>
              </div>
              <div className="flex gap-2">
                {[true, false].map((w) => (
                  <button
                    key={String(w)}
                    aria-label={(w ? "Won" : "Lost") + " · " + name}
                    aria-pressed={picks[name] === w}
                    onClick={() => {
                      const next = { ...picks };
                      if (picks[name] === w) delete next[name];
                      else next[name] = w;
                      setPicks(next);
                    }}
                  >
                    {picks[name] === w ? "✓ " : ""}
                    {w ? "Won" : "Lost"}
                  </button>
                ))}
              </div>
            </div>
          ))}
      </div>
    </>
  );
}

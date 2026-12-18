import {
  N,
  geometry,
  blocs,
  ids,
  demoVersion,
} from "../app/scenarios/contract.ts";
import { slug } from "../app/types.ts";

// Synthetic joint elections, repeated in two equal halves. No private inputs.
export function fixture(names) {
  const districts = [...names]
    .sort()
    .map((name) => ({ name, id: slug(name), present: blocs.map(() => true) }));
  const matrices = [],
    pairs = [],
    settings = {},
    joint = [],
    index = new Map();
  for (const id of ids) {
    const [mode, f, rule] = id.split("-");
    const full = mode === "full",
      key = full ? mode + f : id;
    const contests = { historical: 24, announced: 32, expanded: 62, full: 93 }[
      mode
    ];
    const entry = names.map((_, i) => (i < contests ? N : 0));
    if (!index.has(key)) {
      const n = matrices.length;
      index.set(key, n);
      const draws = [0, 1].map((h) => {
        const wins = names.map((_, i) => {
          const k = (i + 7 * n + 13 * h) % 93;
          return k < 40 + (n % 10)
            ? 0
            : k < 80
              ? 1
              : k < 84
                ? 2
                : k < 87 && entry[i]
                  ? 3
                  : k < 91
                    ? 4
                    : 5;
        });
        const seats = blocs.map((_, i) => wins.filter((v) => v === i).length);
        const outcome = seats.slice(0, 4).findIndex((s) => s >= 47);
        return { wins, seats, outcome: outcome < 0 ? 4 : outcome };
      });
      for (const other of joint)
        pairs.push(
          Array.from({ length: 94 }, (_, i) =>
            draws.reduce(
              (z, v, h) =>
                z +
                ((i === 93
                  ? v.outcome !== other[h].outcome
                  : v.wins[i] !== other[h].wins[i]
                    ? true
                    : false) *
                  N) /
                  2,
              0,
            ),
          ),
        );
      joint.push(draws);
      const count = (test) => (draws.filter(test).length * N) / 2;
      matrices.push({
        entry,
        wins: names.map((_, i) =>
          blocs.map((_, b) => count((v) => v.wins[i] === b)),
        ),
        outcomes: [0, 1, 2, 3, 4].map((b) => count((v) => v.outcome === b)),
        intervals: blocs.map((_, b) =>
          draws.flatMap((v) => [v.seats[b], v.seats[b]]).sort((x, y) => x - y),
        ),
        seats: blocs.map((_, b) => (draws[0].seats[b] + draws[1].seats[b]) / 2),
      });
    }
    const capacity = contests / 93,
      input = 0.15,
      displaced = input * (1 - capacity),
      part = Number(rule.replace(/\D/g, "")) / 100;
    const primary = [0.31, 0.29, 0.1, 0, 0.09, 0.06].map((p, b) =>
      b === 3
        ? input - displaced
        : p +
          displaced *
            (((1 - part) * p) / 0.85 + (rule.startsWith(blocs[b]) ? part : 0)),
    );
    settings[id] = {
      matrix: index.get(key),
      contests,
      capacity,
      input,
      displaced,
      recipient:
        full || !part
          ? null
          : part +
            ((1 - part) * (rule.startsWith("Labor") ? 0.31 : 0.29)) / 0.85,
      primary,
    };
  }
  return {
    schema: 1,
    version: demoVersion,
    geometry,
    cutoff: "2026-12-18",
    draws: N,
    seed: 4713,
    blocs,
    districts,
    settings,
    matrices,
    pairs,
  };
}

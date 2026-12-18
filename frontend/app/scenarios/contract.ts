import { slug } from "../types.ts";

export const N = 50000;
export const version = "20261218-v1";
export const publicOrigin = "https://nsw-votes-2027.maxfbirmingham.workers.dev";
export const demoVersion = "fixture-v1";
export const geometry =
  "98657b8c2bf04fbe1faebf6ba5af25e9fee6d3527a766e30644505f63b25a94c";
export const blocs = [
  "Labor",
  "Coalition",
  "Greens",
  "One Nation",
  "Independents",
  "Others",
];
export const coverage = {
  historical: "Historical recruitment",
  announced: "Announced candidates stand",
  expanded: "Expanded entry",
  full: "All 93 districts",
};
export const identities = {
  "4b": "Use past votes for 2 MPs",
  five: "Use past votes for 7 MPs",
};
export const rules = Object.fromEntries([
  ["proportional", "Proportional"],
  ...blocs
    .slice(0, 2)
    .flatMap((b) => [25, 50, 75, 100].map((n) => [b + n, b + " first"])),
]);
export const ids = Object.keys(coverage).flatMap((m) =>
  Object.keys(identities).flatMap((f) =>
    Object.keys(rules).map((r) => [m, f, r].join("-")),
  ),
);
export type District = { name: string; id: string; present: boolean[] };
export type Setting = {
  matrix: number;
  contests: number;
  capacity: number;
  input: number;
  displaced: number;
  recipient: number | null;
  primary: number[];
};
export type Matrix = {
  wins: number[][];
  entry: number[];
  seats: number[];
  intervals: number[][];
  outcomes: number[];
};
export type Study = {
  schema: number;
  version: string;
  cutoff: string;
  draws: number;
  seed: number;
  geometry: string;
  blocs: string[];
  districts: District[];
  settings: Record<string, Setting>;
  matrices: Matrix[];
  pairs: number[][];
};
export type Source = {
  mode: "private" | "fixture" | "public";
  hash: string;
  version?: string;
};

// Public vintages have a date and a content identifier. The private preview
// and the fixture always use their original, independently pinned versions.
export function publicVersion(id: string, cutoff: string) {
  if (id === version) return cutoff === "2026-12-18";
  if (
    typeof id !== "string" ||
    !/^\d{8}-[0-9a-f]{16}$/.test(id) ||
    typeof cutoff !== "string" ||
    !/^\d{4}-\d{2}-\d{2}$/.test(cutoff) ||
    cutoff < "2026-12-18" ||
    cutoff > "2027-03-13" ||
    !id.startsWith(cutoff.replaceAll("-", ""))
  ) return false;
  const day = new Date(cutoff);
  return Number.isFinite(day.getTime()) && day.toISOString().slice(0, 10) === cutoff;
}
export function changes(s: Study, i: number, j: number) {
  if (i === j) return Array(94).fill(0) as number[];
  const hi = Math.max(i, j);
  return s.pairs[(hi * (hi - 1)) / 2 + Math.min(i, j)];
}
function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Invalid scenario snapshot");
}
function keys(x: object, k: string) {
  check(
    Object.keys(x).sort().join(" ") === k.split(" ").sort().join(" ") &&
      Object.keys(x).length === k.split(" ").length,
  );
}
function list(a: unknown, n: number) {
  check(Array.isArray(a) && a.length === n);
}
const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
const near = (a: number, b: number) => check(Math.abs(a - b) < 1e-9);
function counts(xs: number[], n: number, max = N) {
  list(xs, n);
  check(xs.every((x) => Number.isSafeInteger(x) && x >= 0 && x <= max));
}
function share(x: number) {
  check(Number.isFinite(x) && x >= 0 && x <= 1);
}
function compatible(a: number[], b: number[], k: number) {
  // A switch must cover the total variation and cannot break a forced overlap.
  let distance = 0;
  for (let t = 0; t < a.length; t++) {
    distance += Math.abs(a[t] - b[t]);
    check(a[t] + b[t] + k <= 2 * N);
  }
  check(distance <= 2 * k);
}
export function validate(d: Study, expected: string, names: string[]) {
  keys(
    d,
    "schema version cutoff draws seed geometry blocs districts settings matrices pairs",
  );
  check(
    d.schema === 1 &&
      d.version === expected &&
      (expected === demoVersion
        ? d.cutoff === "2026-12-18"
        : publicVersion(expected, d.cutoff)) &&
      d.draws === N &&
      d.seed === 4713 &&
      d.geometry === geometry,
  );
  list(d.blocs, 6);
  check(d.blocs.every((b, i) => b === blocs[i]));
  list(d.districts, 93);
  list(names, 93);
  check(
    new Set(names).size === 93 &&
      new Set(d.districts.map((x) => x.id)).size === 93,
  );
  const order = [...names].sort();
  d.districts.forEach((x, i) => {
    keys(x, "id name present");
    check(x.name === order[i] && x.id === slug(x.name));
    list(x.present, 6);
    check(x.present.every((v) => typeof v === "boolean") && x.present[3]);
  });
  list(d.matrices, 56);
  d.matrices.forEach((m) => {
    keys(m, "wins entry seats intervals outcomes");
    counts(m.entry, 93);
    counts(m.outcomes, 5);
    check(sum(m.outcomes) === N);
    list(m.intervals, 6);
    list(m.wins, 93);
    list(m.seats, 6);
    m.wins.forEach((r, i) => {
      counts(r, 6);
      check(
        sum(r) === N &&
          r[3] <= m.entry[i] &&
          r.every((v, b) => !v || d.districts[i].present[b]),
      );
    });
    m.seats.forEach((v, b) => {
      check(Number.isFinite(v));
      near(v, sum(m.wins.map((r) => r[b])) / N);
      const q = m.intervals[b];
      counts(q, 4, 93);
      check(q.every((x, i) => i === 0 || x >= q[i - 1]));
      if (b < 4) {
        const k = m.outcomes[b];
        check(
          k * 47 <= Math.round(v * N) &&
            Math.round(v * N) <= k * 93 + (N - k) * 46,
        );
        q.forEach((x, t) =>
          check(x >= 47 === N - k < [1250, 5000, 45000, 48750][t]),
        );
      }
    });
  });
  keys(d.settings, ids.join(" "));
  const unique = new Set<number>();
  for (const id of ids) {
    const x = d.settings[id];
    keys(x, "matrix contests capacity input displaced recipient primary");
    check(Number.isInteger(x.matrix) && x.matrix >= 0 && x.matrix < 56);
    const m = d.matrices[x.matrix],
      [mode, field, rule] = id.split("-");
    const baseline = d.settings[mode + "-4b-proportional"];
    const full = mode === "full";
    if (full)
      check(
        x.matrix === d.settings["full-" + field + "-proportional"].matrix &&
          m.entry.every((n) => n === N),
      );
    if (!full || rule === "proportional") unique.add(x.matrix);
    check(Number.isFinite(x.contests));
    near(x.contests, sum(m.entry) / N);
    check(m.entry.every((n, i) => n === d.matrices[baseline.matrix].entry[i]));
    [x.capacity, x.input, x.displaced].forEach(share);
    near(x.capacity, baseline.capacity);
    near(x.input, d.settings[ids[0]].input);
    list(x.primary, 6);
    x.primary.forEach(share);
    near(sum(x.primary), 1);
    near(x.input - x.primary[3], x.displaced);
    check(x.primary[3] <= x.capacity + 1e-10);
    if (full) {
      near(x.capacity, 1);
      near(x.displaced, 0);
      x.primary.forEach((v, i) =>
        near(v, d.settings["full-" + field + "-proportional"].primary[i]),
      );
    }
    if (rule === "proportional" || !x.displaced || full)
      check(x.recipient === null);
    else {
      check(x.recipient !== null);
      share(x.recipient);
      check(x.recipient + 1e-10 >= Number(rule.replace(/\D/g, "")) / 100);
    }
  }
  check(unique.size === 56);
  list(d.pairs, 1540);
  d.matrices.forEach((m, j) => {
    for (let i = 0; i < j; i++) {
      const a = d.matrices[i],
        p = changes(d, i, j);
      counts(p, 94);
      compatible(a.outcomes, m.outcomes, p[93]);
      for (let r = 0; r < 93; r++) compatible(a.wins[r], m.wins[r], p[r]);
      check(p[93] <= sum(p.slice(0, 93)));
    }
  });
  return d;
}

export type View = { a?: string; b: string; seat?: string };
export const example: View = { b: "historical-five-proportional" };
export function query(d: Pick<Study, "version">, v: View) {
  const p = new URLSearchParams({ v: d.version, b: v.b });
  if (v.a !== undefined) p.set("a", v.a);
  if (v.seat !== undefined) p.set("seat", v.seat);
  return "?" + p;
}
export function readView(d: Study, search: string): View | null {
  if (!search) return example;
  const p = new URLSearchParams(search),
    a = p.get("a"),
    b = p.get("b"),
    seat = p.get("seat");
  if (
    [...p.keys()].some(
      (k) => !["v", "a", "b", "seat"].includes(k) || p.getAll(k).length !== 1,
    ) ||
    p.get("v") !== d.version ||
    !b ||
    !ids.includes(b) ||
    (a !== null && !ids.includes(a)) ||
    (seat !== null && !d.districts.some((x) => x.id === seat))
  )
    return null;
  return { a: a ?? undefined, b, seat: seat ?? undefined };
}
export function publicLink(
  d: Study,
  v: View,
  mode: Source["mode"],
  origin: string,
) {
  const search = query(d, v);
  if (
    mode !== "public" ||
    origin !== publicOrigin ||
    !publicVersion(d.version, d.cutoff) ||
    !readView(d, search)
  )
    return null;
  return publicOrigin + "/scenarios" + search;
}

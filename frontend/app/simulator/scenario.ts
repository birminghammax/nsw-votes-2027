export const groups = [
  "Labor",
  "Coalition",
  "Greens",
  "One Nation",
  "Independents",
  "Others",
  "Undecided",
];
export const presets: Record<string, number[]> = {
  "Even contest": [35, 35, 10, 5, 5, 5, 5, 50, 30, 50, 0],
  "Labor leads": [40, 30, 10, 5, 5, 5, 5, 50, 30, 50, 0],
  "Coalition leads": [30, 40, 10, 5, 5, 5, 5, 50, 30, 50, 0],
  "High exhaustion": [35, 35, 10, 5, 5, 5, 5, 50, 80, 50, 0],
  "Full transfers": [35, 35, 10, 5, 5, 5, 5, 50, 0, 50, 0],
  "Crossbench surge": [25, 25, 15, 10, 15, 5, 5, 50, 30, 50, 0],
  "Late Labor shift": [30, 30, 10, 5, 5, 5, 15, 50, 30, 75, 0],
  "Late Coalition shift": [30, 30, 10, 5, 5, 5, 15, 50, 30, 25, 0],
  "Regional divergence": [35, 35, 10, 5, 5, 5, 5, 50, 30, 50, 8],
};
export const initial = presets["Even contest"];
export function decode(raw: string | null) {
  if (!raw || !/^(-?\d+,){10}-?\d+$/.test(raw)) return initial;
  const a = raw.split(",").map(Number);
  return a.every((n, i) =>
    i === 10 ? Math.abs(n) <= 20 : n >= 0 && n <= 100,
  ) && a.slice(0, 7).reduce((x, y) => x + y) === 100
    ? a
    : initial;
}
// Largest remainders preserve an exact integer budget when another slider moves.
export function change(values: number[], index: number, value: number) {
  const next = values.slice();
  next[index] = value;
  if (index >= 7) return next;
  const remaining = 100 - values[index];
  const portions = groups.flatMap((_, j) =>
    j === index
      ? []
      : [{ j, x: (100 - value) * (remaining ? values[j] / remaining : 1 / 6) }],
  );
  let left = 100 - value;
  for (const { j, x } of portions) {
    next[j] = Math.floor(x);
    left -= next[j];
  }
  for (const { j } of portions
    .sort((a, b) => (b.x % 1) - (a.x % 1))
    .slice(0, left))
    next[j]++;
  return next;
}
export function contest(v: number[], swing: number) {
  const pool = v.slice(2, 6).reduce((a, b) => a + b);
  const exhausted = (pool * v[8]) / 100;
  const continuing = 100 - exhausted;
  const labor = v[0] + (v[6] * v[9]) / 100 + ((pool - exhausted) * v[7]) / 100;
  return {
    exhausted,
    labor: continuing
      ? Math.min(100, Math.max(0, (100 * labor) / continuing + swing))
      : null,
  };
}

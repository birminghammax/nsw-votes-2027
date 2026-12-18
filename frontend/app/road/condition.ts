import type { DrawMatrix } from "../types";
type Matrix = Omit<DrawMatrix, "winners"> & { winners: Uint8Array };
export function condition(
  m: Matrix | null,
  group: string,
  picks: Record<string, boolean>,
) {
  if (!m) return null;
  const code = m.blocs.indexOf(group);
  if (code < 0) return null;
  const columns = Object.entries(picks).map(
    ([name, won]) => [m.districts.indexOf(name), won] as const,
  );
  const tally = new Uint32Array(93);
  let matches = 0,
    majorities = 0;
  for (let i = 0; i < m.winners.length; i += 93) {
    if (columns.some(([j, won]) => (m.winners[i + j] === code) !== won))
      continue;
    matches++;
    let count = 0;
    for (let j = 0; j < 93; j++)
      if (m.winners[i + j] === code) {
        count++;
        tally[j]++;
      }
    if (count >= 47) majorities++;
  }
  return {
    matches,
    majorities,
    chances: Object.fromEntries(
      m.districts.map((name, j) => [name, matches ? tally[j] / matches : null]),
    ),
  };
}

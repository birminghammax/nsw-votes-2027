import { slug, type District, type Shares } from "../types";
export const href = (name: string) => "/electorates/" + slug(name);
export const percent = (n?: number | null, unit = "%") =>
  n == null ? "Unavailable" : (100 * n).toFixed(1) + unit;
export function leading(shares?: Shares | null) {
  const entries = Object.entries(shares ?? {})
    .filter((row): row is [string, number] => row[1] != null)
    .sort((a, b) => b[1] - a[1]);
  if (!entries.length) return null;
  const [party, value] = entries[0];
  return {
    party: entries[1]?.[1] === value ? "Tie" : party,
    value,
    gap: entries.length > 1 ? value - entries[1][1] : null,
  };
}
export const baseline = (d: District) =>
  d.results.find((r) => r.year === "2023");
export function historical(d: District) {
  const pair = baseline(d)?.candidates.filter((c) => c.tcp != null) ?? [];
  const [a, b] = pair.map((c) => c.tcp!);
  return {
    pair:
      pair.length === 2 ? pair.map((c) => c.party ?? c.name).join(" v ") : null,
    margin:
      pair.length === 2 && a + b > 0 ? Math.abs(a - b) / (2 * (a + b)) : null,
  };
}
export function classification(pair: string | null) {
  const parts = pair?.split(/\s+(?:v|vs|versus)\s+|\s*[|/]\s*/i);
  if (parts?.length !== 2 || pair === "Tie") return "Final pair unavailable";
  return parts.some((p) => /^(alp|labor)$/i.test(p)) &&
    parts.some((p) => /^(lib|liberal|nat|nationals?|coalition|lnp)$/i.test(p))
    ? "Labor v Coalition"
    : "Non-classic contests";
}
export const incumbent = (d: District) => d.candidates.find((c) => c.incumbent);
export const partyColour = (p: string) =>
  (
    ({
      labor: "#c5253a",
      alp: "#c5253a",
      lib: "#145bb8",
      liberal: "#145bb8",
      coalition: "#145bb8",
      nat: "#125333",
      nationals: "#125333",
      grn: "#59bb37",
      greens: "#59bb37",
      "one nation": "#ed8120",
      onp: "#ed8120",
      ind: "#007777",
      independent: "#007777",
      independents: "#007777",
    }) as Record<string, string>
  )[p.toLowerCase()] ?? "#707880";

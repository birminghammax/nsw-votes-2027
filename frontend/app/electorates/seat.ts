import { slug, type District, type Shares } from "../types.ts";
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
// Preserve the source label for display. Match whole party names to avoid
// classifying parties such as the Liberal Democrats as Coalition candidates.
const partyNames = new Map<string, string>([
  ["australian labor party (nsw branch)", "labor"],
  ["the liberal party of australia, new south wales division", "liberal"],
  ["liberal party of australia new south wales division", "liberal"],
  ["national party of australia - nsw", "nationals"],
  ["the greens nsw", "greens"],
  ["the greens", "greens"],
  ["alp", "labor"], ["lab", "labor"], ["lib", "liberal"], ["lp", "liberal"],
  ["nat", "nationals"], ["np", "nationals"], ["national", "nationals"],
  ["lnp", "coalition"], ["grn", "greens"], ["gns", "greens"],
  ["onp", "one nation"], ["ind", "independent"], ["independents", "independent"],
]);
function partyKey(label: string) {
  const key = label.trim().toLowerCase().replace(/\s+/g, " ");
  return partyNames.get(key) ?? key;
}
export function classification(pair: string | null) {
  const parts = pair?.split(/\s+(?:v|vs|versus)\s+|\s*[|/]\s*/i).map(partyKey);
  if (parts?.length !== 2 || pair === "Tie") return "Final pair unavailable";
  return parts.includes("labor") &&
    parts.some((p) => ["liberal", "nationals", "coalition"].includes(p))
    ? "Labor v Coalition"
    : "Non-classic contests";
}
export const incumbent = (d: District) => d.candidates.find((c) => c.incumbent);
const colours = new Map([
  ["labor", "#c5253a"], ["liberal", "#145bb8"], ["coalition", "#145bb8"],
  ["nationals", "#125333"], ["greens", "#59bb37"],
  ["one nation", "#ed8120"], ["independent", "#007777"],
]);
export const partyColour = (p: string) => colours.get(partyKey(p)) ?? "#707880";

// Assembly at the study cutoff. See docs/path-a-independent-audit.md.
// These annotations never alter a ballot, matrix or probability.
export const incumbents: Record<
  string,
  { name: string; matched: "both" | "seven" | "neither" }
> = {
  Barwon: { name: "Roy Butler", matched: "neither" },
  "Lake Macquarie": { name: "Greg Piper", matched: "seven" },
  Murray: { name: "Helen Dalton", matched: "both" },
  Orange: { name: "Phil Donato", matched: "both" },
  Pittwater: { name: "Jacqui Scruby", matched: "neither" },
  Sydney: { name: "Alex Greenwich", matched: "seven" },
  "Wagga Wagga": { name: "Joe McGirr", matched: "seven" },
  Wakehurst: { name: "Michael Regan", matched: "seven" },
  Wollondilly: { name: "Judy Hannan", matched: "seven" },
};
export function unmatched(district: string, field: string) {
  const mp = incumbents[district];
  return (
    mp?.matched === "neither" || (mp?.matched === "seven" && field === "4b")
  );
}

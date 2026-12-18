import { example, query, type Study } from "./contract.ts";
import { pc } from "./format.ts";

// The same field with universal entry gives the balanced vote before
// replacement. The Coalition gain includes its part of the proportional pool.
export function coalitionShare(d: Study, id: string) {
  const x = d.settings[id];
  const [mode, field] = id.split("-");
  if (mode === "full" || !x.displaced) return null;
  const before = d.settings["full-" + field + "-proportional"];
  const share = (x.primary[1] - before.primary[1]) / x.displaced;
  if (share < -1e-9 || share > 1 + 1e-9)
    throw Error("Invalid replacement share");
  return Math.abs(share) < 1e-9 ? 0 : Math.abs(share - 1) < 1e-9 ? 1 : share;
}
export function choiceLabel(d: Study, id: string) {
  const share = coalitionShare(d, id);
  const rule = id.split("-")[2];
  if (share === null) return "No displaced votes";
  if (rule === "proportional") return pc(share) + " Coalition · Proportional";
  if (rule.startsWith("Labor"))
    return (
      pc(share) + " Coalition · " + pc(d.settings[id].recipient!) + " Labor"
    );
  return pc(share) + " Coalition";
}
export function presets(d: Study) {
  return [
    ["historical-five-proportional", "Proportional"],
    [
      "historical-five-Coalition50",
      choiceLabel(d, "historical-five-Coalition50"),
    ],
    ["full-five-proportional", "Universal One Nation"],
  ];
}

// Derive the public homepage from the same validated runs as the explorer.
// Keep the full matrices out of the server bundle.
export function forecastSummary(d: Study) {
  const a = example.b;
  const b = presets(d)[1][0];
  return {
    link: "/scenarios" + query(d, { a, b }),
    examples: [a, b].map((id) => {
      const setting = d.settings[id];
      const m = d.matrices[setting.matrix];
      return {
        id,
        contests: Math.round(setting.contests),
        share: pc(coalitionShare(d, id)!),
        outcomes: [0, 4, 1].map((i) => m.outcomes[i] / d.draws),
        seats: m.seats.map((mean, i) => ({
          mean: mean.toFixed(1),
          low: m.intervals[i][1],
          high: m.intervals[i][2],
        })),
      };
    }),
  };
}
export type ForecastSummary = ReturnType<typeof forecastSummary>;

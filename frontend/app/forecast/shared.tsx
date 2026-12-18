export const pct = (n?: number | null) =>
  n == null ? "Unavailable" : (100 * n).toFixed(1) + "%";
export const colours: Record<string, string> = {
  Labor: "bg-labor",
  Coalition: "bg-coalition",
  Liberal: "bg-liberal",
  Nationals: "bg-nationals",
  Greens: "bg-greens",
  "One Nation": "bg-one-nation",
  Independents: "bg-independent",
  Hung: "bg-ink",
};
export function Empty() {
  return (
    <div className="panel">
      <p>
        No election-day forecast has been published. Seat estimates require
        verified polling and reviewed electorate inputs.
      </p>
      <a href="/methodology">How the forecast works</a> ·{" "}
      <a href="/simulator">Try a hypothetical scenario</a>
    </div>
  );
}

export const colours = [
  "var(--color-labor)",
  "var(--color-coalition)",
  "var(--color-greens)",
  "var(--color-one-nation)",
  "var(--color-independent)",
  "var(--color-others)",
  "var(--color-ink)",
];
export function pc(x: number) {
  if (x > 0 && x < 0.001) return "<0.1%";
  if (x > 0.999 && x < 1) return ">99.9%";
  return (x * 100).toFixed(1) + "%";
}
export function delta(x: number) {
  if (Math.abs(x) < 1e-10) return "0.0";
  if (Math.abs(x) < 0.1) return (x > 0 ? "↑" : "↓") + "<0.1";
  return (x > 0 ? "+" : "−") + Math.abs(x).toFixed(1);
}
export function leaders(row: number[]) {
  const max = Math.max(...row);
  return row.flatMap((n, i) => (n === max ? [i] : []));
}
export async function checkedJSON(r: Response, hash: string) {
  if (!r.ok) throw Error("Missing");
  const bytes = await r.arrayBuffer();
  const actual = Array.from(
    new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
    (n) => n.toString(16).padStart(2, "0"),
  ).join("");
  if (hash !== actual) throw Error("Integrity");
  return JSON.parse(new TextDecoder().decode(bytes));
}

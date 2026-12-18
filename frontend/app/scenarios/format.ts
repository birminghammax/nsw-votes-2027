export const colours = [
  "var(--color-labor)",
  "var(--color-coalition)",
  "var(--color-greens)",
  "var(--color-one-nation)",
  "var(--color-independent)",
  "var(--color-others)",
  "var(--color-ink)",
];
export const pc = (x: number, n = 1) =>
  x > 0 && x * 100 < 10 ** -n
    ? "<" + (10 ** -n).toFixed(n) + "%"
    : (x * 100).toFixed(n) + "%";
export function delta(x: number, n = 2) {
  if (Math.abs(x) < 1e-10) return (0).toFixed(n);
  return (
    (x > 0 ? "+" : "−") +
    (Math.abs(x) < 10 ** -n
      ? "<" + (10 ** -n).toFixed(n)
      : Math.abs(x).toFixed(n))
  );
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

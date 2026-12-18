import { historicalOnly } from "../data";
import type { Source } from "./contract";

// Only a separate reviewed entry point can supply this descriptor.
// Never populate from URL state, request headers, a database or an environment flag.
export function explorer() {
  const src = (globalThis as typeof globalThis & { nswScenarios?: Source })
    .nswScenarios;
  return historicalOnly() &&
    src &&
    ["fixture", "private", "public"].includes(src.mode) &&
    /^[0-9a-f]{64}$/.test(src.hash)
    ? src
    : null;
}

import { test } from "node:test";
import assert from "node:assert/strict";
import { condition } from "../road/condition.ts";
import {
  change,
  contest,
  presets,
  initial,
  decode,
} from "../simulator/scenario.ts";
test("Only matching joint simulations count towards majority paths", () => {
  const m = {
    districts: Array.from({ length: 93 }, (_, i) => String(i)),
    blocs: ["Labor", "Coalition"],
    winners: new Uint8Array(186).fill(1, 47, 93).fill(1, 93 + 46),
  };
  assert.equal(condition(m, "Labor", {}).majorities, 1);
  assert.equal(condition(m, "Labor", { 46: true }).matches, 1);
  assert.equal(condition(m, "Labor", { 46: false }).majorities, 0);
  assert.equal(condition(m, "Coalition", { 46: true }).majorities, 1);
  assert.equal(condition(m, "Coalition", { 0: true }).matches, 0);
});
test("Scenario sliders always reconcile and round trip including endpoint settings", () => {
  assert.equal(Object.keys(presets).length, 9);
  for (let values of Object.values(presets)) {
    for (let j = 0; j < 7; j++)
      for (let n = 0; n <= 100; n++) {
        values = change(values, j, n);
        assert.equal(values[j], n);
        assert.equal(
          values.slice(0, 7).reduce((a, b) => a + b),
          100,
        );
        assert.deepEqual(decode(values.join(",")), values);
      }
  }
  assert.equal(decode("10,500"), initial);
  assert.equal(contest(initial, 0).labor, 50);
  assert.equal(contest(change(change(initial, 2, 100), 8, 100), 0).labor, null);
});

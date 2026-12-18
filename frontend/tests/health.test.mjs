import test from "node:test";
import assert from "node:assert/strict";
import { health } from "../continuous/health.mjs";
import calendar from "../continuous/calendar.json" with {type:"json"};

test("independent monitor distinguishes delayed, partial, overdue and final checks", () => {
  const [first, second] = calendar.slots;
  const at = Date.parse(first), hour = 3600_000;
  const check = (now, checked, partial=false) => health(calendar, now, now, { checked, partial });
  assert.equal(check(at - hour, null).next,first);
  assert.equal(check(at,null).status,"due");
  assert.equal(check(at + 2*hour,null).status,"overdue");
  assert.equal(check(at + 2*hour,first).next,second);
  assert.equal(check(at + 2*hour,first,true).status,"partial");
  assert.equal(health(calendar,at,at-hour,{checked:first}).status,"monitor delayed");
  assert.equal(check(Date.parse(calendar.close),first).status,"closed");
});

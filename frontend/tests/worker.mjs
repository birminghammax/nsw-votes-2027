import { unstable_dev } from "wrangler";
import assert from "node:assert/strict";

// No real accounts or credentials. Confirm the packaged Worker fails closed.
const worker = await unstable_dev(".open-next/worker.js", {
  config: "wrangler.jsonc",
  local: true,
  ip: "127.0.0.1",
  persist: false,
  envFiles: [],
  vars: {
    ADMIN_USER: "",
    ADMIN_PASSWORD: "",
    ADMIN_DATABASE_URL: "",
    DATABASE_URL: "",
    REQUIRE_DATABASE: "1",
  },
});
try {
  for (const path of ["/admin", "/api/admin", "/api/admin/backup"]) {
    const response = await worker.fetch(path);
    assert.equal(response.status, 401, path);
    await response.text();
  }
  const response = await worker.fetch("/api/overview");
  if (response.status !== 503)
    throw Error((await response.text()).slice(0, 1400));
  assert.deepEqual(await response.json(), { error: "Public data unavailable" });
  console.log("Worker authentication and missing database checks passed.");
} finally {
  await worker.stop();
}

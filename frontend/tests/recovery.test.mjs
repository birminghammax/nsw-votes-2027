import assert from "node:assert/strict";
import { mkdtemp, writeFile, unlink, rmdir } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { fingerprint, verifyBundle, recovery } from "../history-recovery.mjs";

test("recovery rejects missing, changed and unexpected files", async (t) => {
  const dir = await mkdtemp(join(tmpdir(), "nsw-recovery-"));
  const worker = join(dir, "worker.js");
  const asset = join(dir, "asset.css");
  const extra = join(dir, "unexpected.txt");
  t.after(async () => {
    for (const file of [worker, asset, extra]) {
      try {
        await unlink(file);
      } catch (e) {
        if (e.code !== "ENOENT") throw e;
      }
    }
    await rmdir(dir);
  });
  await writeFile(worker, "original");
  await writeFile(asset, "styles");
  const id = await fingerprint({ "worker.js": worker, "asset.css": asset });
  await verifyBundle(dir, id);
  await writeFile(extra, "unexpected");
  await assert.rejects(verifyBundle(dir, id), /bundle has changed/);
  await unlink(extra);
  await writeFile(worker, "changed");
  await assert.rejects(verifyBundle(dir, id), /bundle has changed/);
  await writeFile(worker, "original");
  await unlink(asset);
  await assert.rejects(verifyBundle(dir, id), /bundle has changed/);
});

test("only content digests identify local recovery bundles", async () => {
  for (const id of ["", "latest", "../other", "a".repeat(63)]) {
    await assert.rejects(recovery(id), assert.AssertionError);
  }
});

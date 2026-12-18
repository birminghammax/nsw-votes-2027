import { guard, privateHeaders } from "../../../../admin-auth.ts";
import { transaction } from "../../../../admin-db.ts";

export async function GET(request: Request) {
  const actor = guard(request);
  if (typeof actor !== "string") return actor;
  const stream = new TransformStream<Uint8Array, Uint8Array>();
  const writer = stream.writable.getWriter();
  const send = (value: string) => writer.write(new TextEncoder().encode(value));
  let report!: (ok: boolean) => void;
  const ready = new Promise<boolean>((resolve) => {
    report = resolve;
  });
  // Keep one snapshot while applying consumer backpressure to each cursor.
  void transaction(async (q) => {
    await q("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ");
    await q(
      "INSERT INTO audit_log(actor,action,entity,entity_key) VALUES ($1,'backup','schema','votes')",
      [actor],
    );
    const tables = await q(
      "SELECT tablename FROM pg_tables WHERE schemaname='votes' ORDER BY tablename",
    );
    const sequences = await q(
      "SELECT sequencename,last_value::text FROM pg_sequences WHERE schemaname='votes'",
    );
    if (!tables.length || tables.some((t) => !/^[a-z_]+$/.test(t.tablename)))
      throw Error("Incomplete backup");
    report(true);
    await send(
      '{"schema":"votes","sequences":' +
        JSON.stringify(sequences) +
        ',"tables":{',
    );
    for (const [index, { tablename }] of tables.entries()) {
      await send((index ? "," : "") + JSON.stringify(tablename) + ":[");
      await q(
        'DECLARE backup_rows NO SCROLL CURSOR FOR SELECT row_to_json(t)::text AS row_data FROM votes."' +
          tablename +
          '" t',
      );
      let first = true;
      const size = [
        "public_draws",
        "pipeline_objects",
        "admin_jobs",
        "staged_returns",
      ].includes(tablename)
        ? 1
        : 100;
      while (true) {
        const rows = await q("FETCH FORWARD " + size + " FROM backup_rows");
        if (!rows.length) break;
        await send((first ? "" : ",") + rows.map((r) => r.row_data).join(","));
        first = false;
      }
      await q("CLOSE backup_rows");
      await send("]");
    }
  })
    .then(async () => {
      await send("}}");
      await writer.close();
    })
    .catch(async () => {
      report(false);
      await writer.abort(new Error("Backup incomplete")).catch(() => {});
    });
  if (!(await ready))
    return new Response("Backup unavailable", {
      status: 503,
      headers: privateHeaders,
    });
  return new Response(stream.readable, {
    headers: {
      ...privateHeaders,
      "Content-Type": "application/json",
      "Content-Disposition": 'attachment; filename="nsw-votes-backup.json"',
    },
  });
}

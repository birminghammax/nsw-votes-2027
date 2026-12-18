import type { Command } from "../../../admin-contract.ts";

export class Invalid extends Error {}
export function check(
  ok: unknown,
  message = "Invalid request. Check the fields and try again.",
): asserts ok {
  if (!ok) throw new Invalid(message);
}
function text(v: unknown, n = 128): v is string {
  return (
    typeof v === "string" &&
    v.trim().length > 0 &&
    v.length <= n &&
    !/[\x00-\x1f]/.test(v)
  );
}
function object(v: unknown): asserts v is Record<string, any> {
  check(
    v &&
      typeof v === "object" &&
      !Array.isArray(v) &&
      Object.keys(v).every(
        (k) =>
          text(k) && !["__proto__", "constructor", "prototype"].includes(k),
      ),
  );
}
function keys(v: object, allowed: string) {
  check(
    Object.keys(v).every((k) => allowed.split(" ").includes(k)),
    "Unexpected field. Check the input format.",
  );
}
const id = (v: unknown) => text(v, 18) && /^[1-9]\d*$/.test(v);
const range = (v: unknown, min: number, max: number) =>
  typeof v === "number" && v >= min && v <= max;
function url(v: unknown) {
  check(
    text(v, 2048) && /^https:\/\/[a-z0-9.-]+\.[a-z]+(\/[^\s\\#]*)?$/i.test(v),
    "Use a public HTTPS address without credentials or fragments.",
  );
  try {
    check(!new URL(v).hostname.endsWith(".local"));
  } catch {
    throw new Invalid("Invalid URL.");
  }
}
function model(v: unknown) {
  object(v);
  for (const [k, x] of Object.entries(v)) {
    if (k === "house_bias" || k === "demographic_beta") {
      object(x);
      for (const vals of Object.values(x)) {
        object(vals);
        check(Object.values(vals).every((b) => range(b, -1, 1)));
      }
    } else if (k === "mode_precision") {
      object(x);
      check(Object.values(x).every((p) => range(p, 0.001, 100)));
    } else if (k === "half_life") check(range(x, 1, 365));
    else if (k === "seed") check(Number.isSafeInteger(x) && x >= 0);
    else if (k === "draws")
      check(Number.isInteger(x) && range(x, 50000, 200000));
    else if (k === "incumbency") check(range(x, -1, 1));
    else
      check(
        [
          "common_sd",
          "pollster_sd",
          "region_sd",
          "seat_sd",
          "drift_sd_30d",
        ].includes(k) && range(x, 0, 1),
        "Unknown or invalid model parameter.",
      );
  }
}
export function validate(v: unknown): Command {
  object(v);
  check(JSON.stringify(v).length <= (v.action === "upload" ? 2800000 : 65536));
  switch (v.action) {
    case "preview":
      keys(v, "action");
      break;
    case "restore":
    case "publish":
      keys(v, "action forecast_id reason");
      check(id(v.forecast_id) && text(v.reason, 500));
      break;
    case "review":
      keys(v, "action poll_id revision tier reason duplicate_of");
      check(
        id(v.poll_id) &&
          Number.isInteger(v.revision) &&
          v.revision > 0 &&
          text(v.reason, 500) &&
          ["VERIFIED", "QUARANTINED", "EXCLUDED"].includes(v.tier),
      );
      if (v.duplicate_of !== undefined)
        check(
          id(v.duplicate_of) &&
            v.duplicate_of !== v.poll_id &&
            v.tier === "EXCLUDED",
          "A duplicate requires a different verified poll ID and an exclusion decision.",
        );
      break;
    case "source": {
      keys(
        v,
        "action name category homepage enabled access_method access_tier min_interval_seconds extraction_config",
      );
      check(
        text(v.name) &&
          v.name.trim() === v.name &&
          ["pollster", "analysis", "media", "official", "standards"].includes(
            v.category,
          ),
      );
      if (v.homepage !== null) url(v.homepage);
      check(
        ["MANUAL_UPLOAD", "BLOCKED", "PUBLIC_FILE", "PUBLIC_WEB"].includes(
          v.access_method,
        ) &&
          [
            "VERIFIED",
            "PROVISIONAL",
            "RESTRICTED",
            "QUARANTINED",
            "EXCLUDED",
          ].includes(v.access_tier),
      );
      const n = v.min_interval_seconds;
      check(n === null || (Number.isInteger(n) && range(n, 1, 86400)));
      check(
        typeof v.enabled === "boolean" &&
          (!v.enabled ||
            (v.homepage &&
              v.access_method.startsWith("PUBLIC_") &&
              v.access_tier === "VERIFIED" &&
              n)),
        "Automation requires verified public access, an HTTPS endpoint and a positive interval.",
      );
      const cfg = v.extraction_config;
      object(cfg);
      keys(
        cfg,
        "parser selector field_map field_selectors version approved_by rows_key year approved_sha256",
      );
      for (const [key, value] of Object.entries(cfg)) {
        if (["field_map", "field_selectors"].includes(key)) {
          object(value);
          check(Object.values(value).every((x) => text(x, 512)));
        } else if (value !== null)
          check(
            text(value, 512) ||
              (["year", "version"].includes(key) &&
                Number.isSafeInteger(value)),
          );
      }
      check(
        cfg.parser == null ||
          [
            "leads",
            "partial",
            "results",
            "syndicated",
            "wikimedia",
            "gemini",
          ].includes(cfg.parser),
      );
      if (cfg.parser === "wikimedia") check(v.name === "Wikipedia");
      if (cfg.parser === "gemini")
        check(
          v.category !== "official" &&
            text(cfg.approved_by) &&
            typeof cfg.approved_sha256 === "string" &&
            /^[a-f0-9]{64}$/.test(cfg.approved_sha256),
        );
      break;
    }
    case "settings":
      keys(v, "action paused email_enabled threshold_pp model");
      check(
        typeof v.paused === "boolean" &&
          typeof v.email_enabled === "boolean" &&
          range(v.threshold_pp, 0.01, 100),
      );
      model(v.model);
      break;
    case "upload": {
      keys(v, "action source format base64");
      check(
        text(v.source) &&
          typeof v.base64 === "string" &&
          ["pdf", "csv", "xlsx"].includes(v.format),
      );
      const raw = Buffer.from(v.base64, "base64");
      check(
        raw.length > 0 &&
          raw.length <= 2097152 &&
          raw.toString("base64") === v.base64,
        "Choose a non-empty file up to 2 MiB.",
      );
      check(
        v.format === "pdf"
          ? raw.subarray(0, 5).toString() === "%PDF-"
          : v.format === "xlsx"
            ? raw.readUInt32LE(0) === 0x04034b50
            : !raw.includes(0) && raw.includes(44),
        "File contents do not match the selected format.",
      );
      break;
    }
    case "poll": {
      keys(v, "action source poll");
      const p = v.poll;
      object(p);
      check(
        text(v.source) &&
          v.source === p.pollster &&
          p.scope === "NSW_STATE" &&
          p.house === "ASSEMBLY",
      );
      keys(
        p,
        "pollster scope house district url population field_start field_end published_at mode sample_size effective_size estimates sponsor questionnaire weighting undecided_method preference_method overlap_group wave_id correction partial",
      );
      for (const [k, x] of Object.entries(p)) {
        if (x == null) continue;
        if (k === "sample_size" || k === "effective_size")
          check(
            range(x, 1, 2147483647) &&
              (k === "effective_size" || Number.isInteger(x)),
          );
        else if (k === "correction" || k === "partial")
          check(typeof x === "boolean");
        else if (k === "url") url(x);
        else if (k === "published_at")
          check(
            text(x) &&
              Date.parse(x) <= Date.now() &&
              /(Z|[+-]\d\d:\d\d)$/.test(x),
          );
        else if (k.startsWith("field_"))
          check(
            text(x) &&
              /^\d{4}-\d\d-\d\d$/.test(x) &&
              Date.parse(x) <= Date.now() &&
              new Date(x).toISOString().startsWith(x),
          );
        else if (k !== "estimates") check(text(x, 2048));
      }
      check(
        p.url &&
          p.field_start &&
          p.field_end &&
          p.field_start <= p.field_end &&
          p.published_at &&
          p.population &&
          p.mode &&
          p.sample_size &&
          p.questionnaire &&
          !p.partial,
        "Manual verification requires a complete disclosure.",
      );
      object(p.estimates);
      keys(
        p.estimates,
        "primary 2pp 2cp 3pp preferred_premier approval disapproval net_approval undecided exhaustion",
      );
      check(Object.keys(p.estimates).length > 0);
      for (const [k, series] of Object.entries(p.estimates)) {
        object(series);
        check(
          Object.keys(series).length &&
            Object.values(series).every((x) =>
              range(x, k === "net_approval" ? -100 : 0, 100),
            ),
          "Enter complete numeric estimates in percentage points.",
        );
      }
      break;
    }
    default:
      throw new Invalid("Unknown command.");
  }
  return v as Command;
}

export async function command(request: Request) {
  check(
    request.headers.get("content-type")?.split(";")[0] === "application/json" &&
      request.body,
  );
  const reader = request.body.getReader(),
    chunks: Uint8Array[] = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.length;
    if (size > 2800000) {
      await reader.cancel();
      throw new Invalid("Request too large.");
    }
    chunks.push(value);
  }
  try {
    return validate(
      JSON.parse(
        new TextDecoder("utf-8", { fatal: true }).decode(Buffer.concat(chunks)),
      ),
    );
  } catch (error) {
    if (error instanceof Invalid) throw error;
    throw new Invalid("Invalid request data.");
  }
}

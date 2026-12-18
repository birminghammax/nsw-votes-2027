import type { Command } from "../../../admin-contract.ts";
import type { Query } from "../../../admin-db.ts";
import { check } from "./validation.ts";

export async function state(q: Query) {
  const [settings] = await q(
    "SELECT paused,email_enabled,threshold_pp::float,model FROM admin_settings",
  );
  const sources = await q(
    "SELECT name,category,homepage,access_tier,access_method,min_interval_seconds,enabled,extraction_config,last_checked_at FROM sources ORDER BY name",
  );
  const jobs = await q(
    "SELECT id::text,actor,payload->>'action' task,status,created_at,result FROM admin_jobs ORDER BY admin_jobs.id DESC LIMIT 50",
  );
  const forecasts =
    await q(`SELECT f.id::text, f.as_of, p.published_at, s.draws,
 f.id::text=coalesce((SELECT election_day FROM active_override),
    (SELECT f2.id::text FROM publications p2 JOIN forecasts f2 ON p2.forecast_id=f2.id
     WHERE f2.kind='ELECTION_DAY' AND f2.election='2027' AND f2.house='ASSEMBLY'
       AND p2.published_at<=now() ORDER BY p2.published_at DESC,f2.id DESC LIMIT 1)) AS active,
 json_build_object('Labor',labor_majorities::float/draws,'Coalition',coalition_majorities::float/draws,
 'Other',other_majorities::float/draws,'Hung',hung::float/draws) probabilities
 FROM forecasts f JOIN simulations s ON f.id=s.forecast_id
 LEFT JOIN publications p ON p.forecast_id=f.id
 WHERE f.kind='ELECTION_DAY' AND f.election='2027' AND f.house='ASSEMBLY' AND NOT synthetic
 ORDER BY f.calculated_at DESC`);
  const polls =
    await q(`SELECT DISTINCT ON(p.id) p.id::text poll_id,v.revision,s.name,p.district,v.published_at,
 v.sample_size,v.estimates,v.questions,v.field_start,v.field_end,v.population,v.mode,r.tier,r.reason,t.url,
 v.parser_version, array(select url from poll_links l where l.poll_id=p.id and l.revision=v.revision
 order by l.url) evidence_links
 FROM polls p JOIN sources s ON s.id=p.pollster JOIN poll_revisions v ON v.poll_id=p.id
 JOIN reviews r ON r.poll_id=v.poll_id AND r.revision=v.revision
 JOIN retrievals t ON t.id=v.primary_retrieval
 WHERE p.house='ASSEMBLY' ORDER BY p.id DESC,v.revision DESC,r.reviewed_at DESC,r.id DESC`);
  const quarantine =
    await q(`SELECT t.id::text,s.name,t.url,t.retrieved_at,t.tier,
 coalesce(i.reason,t.error_detail) reason FROM retrievals t JOIN sources s ON t.source_id=s.id
 LEFT JOIN intake i ON i.retrieval_id=t.id WHERE t.tier IN ('QUARANTINED','RESTRICTED')
 AND i.poll_id IS NULL ORDER BY t.id DESC LIMIT 100`);
  const audit = await q(
    "SELECT happened_at,actor,action,entity,entity_key,details FROM audit_log ORDER BY id DESC LIMIT 100",
  );
  const runs = await q(
    "SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 20",
  );
  const leads = await q(
    "SELECT title,url,found_at FROM discovery_queue WHERE tier='PROVISIONAL' ORDER BY found_at DESC LIMIT 30",
  );
  return {
    settings,
    sources,
    jobs,
    forecasts,
    polls,
    quarantine,
    audit,
    runs,
    leads,
  };
}

export async function execute(q: Query, actor: string, c: Command) {
  async function log(entity: string, key: string, details: object) {
    await q(
      "INSERT INTO audit_log(actor,action,entity,entity_key,details) VALUES ($1,$2,$3,$4,$5)",
      [actor, c.action, entity, key, JSON.stringify(details)],
    );
  }
  switch (c.action) {
    case "source": {
      const saved = await q(
        `INSERT INTO sources(name,category,homepage,enabled,access_method,access_tier,min_interval_seconds,extraction_config)
 VALUES($1,$2,$3,$4,$5,$6,$7,$8)
 ON CONFLICT(name) DO UPDATE SET homepage=$3,enabled=$4,access_method=$5,access_tier=$6,min_interval_seconds=$7,extraction_config=$8
 WHERE sources.category=$2 RETURNING id`,
        [
          c.name,
          c.category,
          c.homepage,
          c.enabled,
          c.access_method,
          c.access_tier,
          c.min_interval_seconds,
          JSON.stringify(c.extraction_config),
        ],
      );
      check(saved.length, "Existing sources must retain their category.");
      await log("source", c.name, c);
      return "Source saved.";
    }
    case "settings":
      await q(
        "UPDATE admin_settings SET paused=$1,email_enabled=$2,threshold_pp=$3,model=$4 WHERE singleton",
        [c.paused, c.email_enabled, c.threshold_pp, JSON.stringify(c.model)],
      );
      await log("settings", "global", c);
      return "Settings saved.";
    case "publish":
    case "restore":
      await q("SELECT activate_forecast($1::bigint,$2,$3,$4)", [
        c.forecast_id,
        c.action,
        actor,
        c.reason,
      ]);
      return c.action === "publish"
        ? "Forecast published."
        : "Forecast restored.";
    case "review": {
      await q("LOCK TABLE reviews IN SHARE ROW EXCLUSIVE MODE");
      const records = await q(
        `SELECT v.revision, v.field_start IS NOT NULL AND v.field_end IS NOT NULL
 AND v.sample_size IS NOT NULL AND v.published_at<=now() AND v.mode IS NOT NULL AND v.population IS NOT NULL
 AND v.questions->>'questionnaire' IS NOT NULL AND v.questions->>'partial'='false'
 AND t.tier IN ('PROVISIONAL','VERIFIED') AND t.url IS NOT NULL
 AND NOT EXISTS(SELECT FROM jsonb_each(v.estimates) e CROSS JOIN LATERAL jsonb_each(e.value) x WHERE x.value='null'::jsonb)
 AS complete FROM poll_revisions v JOIN retrievals t ON t.id=v.primary_retrieval
 JOIN polls p ON p.id=v.poll_id WHERE v.poll_id=$1 AND p.house='ASSEMBLY' ORDER BY v.revision DESC LIMIT 1`,
        [c.poll_id],
      );
      check(
        records[0]?.revision === c.revision,
        "Reload the latest poll revision.",
      );
      check(
        c.tier !== "VERIFIED" || records[0].complete,
        "This disclosure is incomplete. Submit a complete correction before verification.",
      );
      if (c.duplicate_of) {
        const [target] = await q(
          `SELECT r.tier FROM reviews r JOIN polls a ON r.poll_id=a.id JOIN polls b ON b.id=$2
 WHERE a.id=$1 AND a.pollster=b.pollster AND a.house=b.house AND a.district IS NOT DISTINCT FROM b.district
 ORDER BY r.revision DESC,r.reviewed_at DESC,r.id DESC LIMIT 1`,
          [c.duplicate_of, c.poll_id],
        );
        check(
          target?.tier === "VERIFIED",
          "Choose a verified canonical poll for this firm and contest.",
        );
      }
      await q(
        "INSERT INTO reviews(poll_id,revision,tier,reviewer,reason) VALUES ($1,$2,$3,$4,$5)",
        [
          c.poll_id,
          c.revision,
          c.tier,
          actor,
          c.duplicate_of
            ? "Duplicate of #" + c.duplicate_of + ". " + c.reason
            : c.reason,
        ],
      );
      await log("poll", c.poll_id, c);
      return "Review recorded.";
    }
    default: {
      if (c.action !== "preview")
        check(
          (
            await q(
              "SELECT 1 FROM sources WHERE name=$1 AND category='pollster' AND access_method<>'BLOCKED' AND access_tier IN ('PROVISIONAL','VERIFIED')",
              [c.source],
            )
          ).length,
          "Choose an authorised polling firm.",
        );
      const [row] = await q(
        "INSERT INTO admin_jobs(actor,payload) VALUES ($1,$2) RETURNING id::text",
        [actor, JSON.stringify(c)],
      );
      await log("admin_job", row.id, { task: c.action });
      return (
        "Job #" +
        row.id +
        " queued. Check Activity after the private runner finishes."
      );
    }
  }
}

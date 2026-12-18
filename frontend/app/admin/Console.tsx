"use client";
import { useEffect, useState, type FormEvent } from "react";
import type { state } from "../api/admin/operations";
import "./console.css";

type State = Awaited<ReturnType<typeof state>>;
const sections = [
  "Activity",
  "Sources",
  "Intake",
  "Review",
  "Forecasts",
  "Settings",
];
const format = (v: unknown) => JSON.stringify(v, null, 2);
const when = (s: string) =>
  s
    ? new Date(s).toLocaleString("en-AU", {
        timeZone: "Australia/Sydney",
        dateStyle: "medium",
        timeStyle: "short",
      })
    : "Never";
const options = (values: string[]) =>
  values.map((v) => <option key={v}>{v}</option>);
const empty = {
  homepage: null,
  enabled: false,
  min_interval_seconds: null,
  name: "",
  category: "pollster",
  access_tier: "PROVISIONAL",
  access_method: "MANUAL_UPLOAD",
  extraction_config: {},
};
function List({ title, rows }: { title: string; rows: Record<string, any>[] }) {
  return (
    <article>
      <h3>{title}</h3>
      {!rows.length && <p>No records yet.</p>}
      {rows.map((row, i) => (
        <details key={i}>
          <summary>
            {row.task
              ? "#" + row.id + " · " + row.task + " · " + row.status
              : row.slot
                ? row.slot + " · " + (row.outcome ?? "running")
                : (row.title ??
                  (row.action
                    ? row.action +
                      " · " +
                      row.actor +
                      " · " +
                      when(row.happened_at)
                    : row.name +
                      " · " +
                      row.tier +
                      " · " +
                      when(row.retrieved_at)))}
          </summary>
          <pre>{format(row)}</pre>
        </details>
      ))}
    </article>
  );
}

export default function Console({ actor }: { actor: string }) {
  const [data, setData] = useState<State>();
  const [tab, setTab] = useState("Activity");
  const [selected, setSelected] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  async function refresh() {
    try {
      const res = await fetch("/api/admin", { cache: "no-store" });
      if (!res.ok) throw Error();
      setData(await res.json());
    } catch {
      setData(undefined);
      setNotice(
        "The console cannot reach the administration database. Check the connection and sign-in.",
      );
    }
  }
  useEffect(() => {
    void refresh();
  }, []);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const form = e.currentTarget,
      fields = new FormData(form);
    const get = (key: string) => String(fields.get(key) ?? "").trim();
    const json = (key: string) => JSON.parse(get(key) || "{}");
    const checked = (key: string) => fields.has(key);
    const action = get("action"),
      source = get("source");
    let body: Record<string, unknown> = { action };
    setBusy(true);
    try {
      switch (action) {
        case "source":
          body = {
            action,
            name: get("name"),
            category: get("category"),
            homepage: get("homepage") || null,
            access_tier: get("access_tier"),
            access_method: get("access_method"),
            min_interval_seconds: Number(get("seconds")) || null,
            enabled: checked("enabled"),
            extraction_config: json("config"),
          };
          break;
        case "poll":
          body = {
            action,
            source,
            poll: {
              ...json("metadata"),
              pollster: source,
              scope: "NSW_STATE",
              house: "ASSEMBLY",
              url: get("url"),
              field_start: get("start") || null,
              field_end: get("end") || null,
              published_at: get("published") || null,
              sample_size: Number(get("sample")) || null,
              mode: get("mode") || null,
              population: get("population") || null,
              questionnaire: get("questionnaire") || null,
              estimates: json("estimates"),
            },
          };
          break;
        case "upload": {
          const file = fields.get("file") as File;
          if (!file.size || file.size > 2097152)
            throw Error("Choose a non-empty file up to 2 MiB.");
          const bytes = new Uint8Array(await file.arrayBuffer());
          let binary = "";
          for (let i = 0; i < bytes.length; i += 8192)
            binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
          body = {
            action,
            source,
            format: file.name.split(".").pop()?.toLowerCase(),
            base64: btoa(binary),
          };
          break;
        }
        case "settings":
          body = {
            action,
            paused: checked("paused"),
            email_enabled: checked("email_enabled"),
            threshold_pp: Number(get("threshold")),
            model: json("model"),
          };
          break;
        case "review":
          body = {
            action,
            poll_id: get("poll_id"),
            revision: Number(get("revision")),
            reason: get("reason"),
            tier: get("tier"),
            duplicate_of: get("duplicate") || undefined,
          };
          break;
        case "restore":
        case "publish":
          if (
            !confirm(
              "Make forecast #" +
                get("forecast_id") +
                " and its matching nowcast and average public?",
            )
          )
            return;
          body = {
            action,
            forecast_id: get("forecast_id"),
            reason: get("reason"),
          };
          break;
      }
      setNotice("Saving…");
      const res = await fetch("/api/admin", {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-nsw-admin": "1" },
        body: JSON.stringify(body),
      });
      const result = await res.json();
      setNotice(result.message);
      if (res.ok) {
        if (action === "upload" || action === "poll") form.reset();
        if (action === "source") setSelected(get("name"));
        await refresh();
      }
    } catch (error) {
      setNotice(
        error instanceof SyntaxError
          ? "Check the JSON fields and sign-in."
          : error instanceof Error
            ? error.message
            : "Could not save.",
      );
    } finally {
      setBusy(false);
    }
  }
  const src = data?.sources.find((s) => s.name === selected) ?? empty;
  const firm = (
    <label>
      Polling firm
      <select name="source" required defaultValue="">
        <option value="" disabled>
          Select a firm
        </option>
        {options(
          data?.sources
            .filter((s) => s.category === "pollster")
            .map((s) => s.name) ?? [],
        )}
      </select>
    </label>
  );
  const reason = (
    <label>
      Reason
      <input name="reason" required maxLength={500} />
    </label>
  );
  const submitButton = (text: string) => (
    <button disabled={busy} className="commit">
      {text}
    </button>
  );
  return (
    <div className="admin-console">
      <div className="identity">
        Signed in as {actor} · Sydney time
        <button onClick={() => void refresh()} disabled={busy}>
          Refresh
        </button>
      </div>
      <h1>Administration</h1>
      <div
        className="sections"
        role="group"
        aria-label="Administration sections"
      >
        {sections.map((t) => (
          <button
            key={t}
            aria-pressed={tab === t}
            onClick={() => {
              setTab(t);
              setNotice("");
            }}
          >
            {t}
          </button>
        ))}
      </div>
      <div role="status" className="notice">
        {notice || (!data ? "Loading console…" : "")}
      </div>
      {data && (
        <section key={tab}>
          <h2>{tab}</h2>
          {tab === "Activity" && (
            <>
              <div className="summary">
                {[
                  [
                    "Scheduled processing",
                    data.settings.paused ? "Paused" : "Allowed",
                  ],
                  [
                    "Enabled sources",
                    data.sources.filter((s) => s.enabled).length +
                      " / " +
                      data.sources.length,
                  ],
                  ["Latest run", data.runs[0]?.outcome ?? "No completed run"],
                ].map(([k, v]) => (
                  <div key={k}>
                    {k}
                    <strong>{v}</strong>
                  </div>
                ))}
              </div>
              <p>
                Schedule and delivery also depend on the workflow and server
                credentials.
              </p>
              <div className="panels">
                <List title="Manual jobs" rows={data.jobs} />
                <List title="Scheduled runs" rows={data.runs} />
              </div>
              <List title="Audit log · latest 100 events" rows={data.audit} />
              <a href="/api/admin/backup" download>
                Download private database backup (JSON)
              </a>
              <p>
                Includes all votes tables and sensitive submissions. Keep the
                export encrypted and verify it before relying on it.
              </p>
            </>
          )}
          {tab === "Sources" && (
            <>
              <label>
                Source register
                <select
                  value={selected}
                  onChange={(e) => setSelected(e.target.value)}
                >
                  <option value="">Add a source</option>
                  {data.sources.map((s) => (
                    <option key={s.name} value={s.name}>
                      {s.name} · {s.enabled ? "Enabled" : "Off"}
                    </option>
                  ))}
                </select>
              </label>
              <form key={selected} onSubmit={submit}>
                <input type="hidden" name="action" value="source" />
                <div className="panels">
                  <label>
                    Name
                    <input
                      name="name"
                      readOnly={!!selected}
                      required
                      defaultValue={src.name}
                    />
                  </label>
                  <label>
                    Category
                    <select name="category" defaultValue={src.category}>
                      {options(
                        selected
                          ? [src.category]
                          : [
                              "pollster",
                              "media",
                              "official",
                              "analysis",
                              "standards",
                            ],
                      )}
                    </select>
                  </label>
                  <label>
                    Access method
                    <select
                      name="access_method"
                      defaultValue={src.access_method}
                    >
                      {options([
                        "MANUAL_UPLOAD",
                        "BLOCKED",
                        "PUBLIC_WEB",
                        "PUBLIC_FILE",
                      ])}
                    </select>
                  </label>
                  <label>
                    Access tier
                    <select name="access_tier" defaultValue={src.access_tier}>
                      {options([
                        "PROVISIONAL",
                        "VERIFIED",
                        "RESTRICTED",
                        "QUARANTINED",
                        "EXCLUDED",
                      ])}
                    </select>
                  </label>
                  <label>
                    Public HTTPS address
                    <input
                      name="homepage"
                      type="url"
                      defaultValue={src.homepage ?? ""}
                    />
                  </label>
                  <label>
                    Minimum interval in seconds
                    <input
                      name="seconds"
                      type="number"
                      min={1}
                      defaultValue={src.min_interval_seconds ?? ""}
                    />
                  </label>
                </div>
                <label>
                  Extraction configuration (JSON)
                  <textarea
                    rows={5}
                    name="config"
                    defaultValue={format(src.extraction_config)}
                  />
                </label>
                <label>
                  <input
                    type="checkbox"
                    name="enabled"
                    defaultChecked={src.enabled}
                  />{" "}
                  Enable automated collection after reviewing terms and adapter
                  support
                </label>
                {submitButton("Save source")}
              </form>
              <List title="Discovery leads" rows={data.leads} />
            </>
          )}
          {tab === "Intake" && (
            <>
              <p>
                Submit authorised NSW Assembly disclosures only. Missing fields
                remain unknown. Follow the job in Activity.
              </p>
              <form onSubmit={submit}>
                <input type="hidden" name="action" value="upload" />
                <h3>Upload a disclosure</h3>
                <div className="panels">
                  {firm}
                  <label>
                    CSV, XLSX or labelled PDF · 2 MiB maximum
                    <input
                      type="file"
                      required
                      name="file"
                      accept=".csv,.xlsx,.pdf"
                    />
                  </label>
                </div>
                {submitButton("Queue file")}
              </form>
              <form onSubmit={submit}>
                <input type="hidden" name="action" value="poll" />
                <h3>Enter a poll</h3>
                <p>
                  Only enter complete, reviewed disclosures. Valid entries are
                  verified under your administrator identity.
                </p>
                <div className="panels">
                  {firm}
                  <label>
                    Public citation
                    <input
                      type="url"
                      required
                      name="url"
                      placeholder="https://"
                    />
                  </label>
                  <label>
                    First fieldwork day
                    <input type="date" name="start" required />
                  </label>
                  <label>
                    Last fieldwork day
                    <input type="date" name="end" required />
                  </label>
                  <label>
                    Published (ISO date and time with offset)
                    <input
                      name="published"
                      required
                      placeholder="YYYY-MM-DDThh:mm+hh:mm"
                    />
                  </label>
                  <label>
                    Sample size
                    <input type="number" name="sample" min={1} required />
                  </label>
                  <label>
                    Survey mode
                    <input name="mode" required />
                  </label>
                  <label>
                    Population
                    <input name="population" required />
                  </label>
                </div>
                <label>
                  Questionnaire
                  <input name="questionnaire" required />
                </label>
                <label>
                  Estimates in percentage points (JSON)
                  <textarea
                    rows={4}
                    name="estimates"
                    required
                    placeholder={
                      '{"primary":{"Labor":null,"Coalition":null,"Others":null}}'
                    }
                  />
                </label>
                <label>
                  Additional fields such as district, wave_id or correction
                  (JSON)
                  <textarea name="metadata" defaultValue="{}" />
                </label>
                {submitButton("Queue poll")}
              </form>
            </>
          )}
          {tab === "Review" && (
            <>
              <h3>Poll decisions</h3>
              <p>
                Check the disclosure, dates and contest. Stored estimates use
                fractions. To resolve a duplicate, choose EXCLUDED and supply
                the verified canonical ID.
              </p>
              {!data.polls.length && <p>No polls recorded.</p>}
              {data.polls.map((p) => (
                <details key={p.poll_id + "-" + p.revision + "-" + p.tier}>
                  <summary>
                    #{p.poll_id} · {p.name} · {p.field_end ?? "Unknown dates"} ·{" "}
                    {p.tier}
                  </summary>
                  <pre>{format(p)}</pre>
                  <form onSubmit={submit}>
                    <input type="hidden" name="action" value="review" />
                    <input type="hidden" name="poll_id" value={p.poll_id} />
                    <input type="hidden" name="revision" value={p.revision} />
                    <label>
                      Decision
                      <select name="tier" required defaultValue="">
                        <option value="" disabled>
                          Choose a decision
                        </option>
                        {options(["QUARANTINED", "VERIFIED", "EXCLUDED"])}
                      </select>
                    </label>
                    <label>
                      Duplicate of poll ID (optional)
                      <input name="duplicate" inputMode="numeric" />
                    </label>
                    {reason}
                    {submitButton("Record decision")}
                  </form>
                </details>
              ))}
              <List
                title="Quarantined and restricted retrievals"
                rows={data.quarantine}
              />
              <p>
                Where a retrieval has no usable poll, submit a corrected
                disclosure from Intake after resolving the access or layout
                issue.
              </p>
            </>
          )}
          {tab === "Forecasts" && (
            <>
              <p>
                A preview runs privately using the active reviewed snapshot and
                eligible polls. Refresh after the job finishes to inspect the
                probabilities. Publishing or restoring selects the whole batch.
              </p>
              <form onSubmit={submit}>
                <input type="hidden" name="action" value="preview" />
                {submitButton("Queue forecast preview")}
              </form>
              {data.forecasts.map((f) => (
                <details key={f.id}>
                  <summary>
                    #{f.id} · {when(f.as_of)} ·{" "}
                    {f.active
                      ? "Current forecast"
                      : f.published_at
                        ? "Published"
                        : "Preview"}
                  </summary>
                  <p>
                    {f.draws.toLocaleString("en-AU")} draws · Election-day
                    probabilities
                  </p>
                  <dl>
                    {Object.entries(f.probabilities).map(([name, n]) => (
                      <div key={name}>
                        <dt>
                          {name === "Hung"
                            ? "Hung parliament"
                            : name + " majority"}
                        </dt>
                        <dd>{(Number(n) * 100).toFixed(2)}%</dd>
                      </div>
                    ))}
                  </dl>
                  <form onSubmit={submit}>
                    <input
                      type="hidden"
                      name="action"
                      value={f.published_at ? "restore" : "publish"}
                    />
                    <input type="hidden" name="forecast_id" value={f.id} />
                    {reason}
                    {submitButton(
                      f.published_at ? "Restore forecast" : "Publish preview",
                    )}
                  </form>
                </details>
              ))}
            </>
          )}
          {tab === "Settings" && (
            <form onSubmit={submit}>
              <input type="hidden" name="action" value="settings" />
              <h3>Schedule and notifications</h3>
              <p>
                Monday collection at 04:00 and digest at 07:00 Sydney time. The
                campaign timetable accelerates from February.
              </p>
              <label>
                <input
                  type="checkbox"
                  name="paused"
                  defaultChecked={data.settings.paused}
                />{" "}
                Pause scheduled processing
              </label>
              <label>
                <input
                  type="checkbox"
                  name="email_enabled"
                  defaultChecked={data.settings.email_enabled}
                />{" "}
                Allow email when server delivery is enabled
              </label>
              <label>
                Alert threshold in percentage points
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  max="100"
                  name="threshold"
                  defaultValue={data.settings.threshold_pp ?? 5}
                  required
                />
              </label>
              <h3>Model and polling firms</h3>
              <p>
                Enter reviewed overrides only. Use house_bias for firm and party
                adjustments in fractions, mode_precision for survey modes and
                half_life for recency in days. An empty object clears overrides.
              </p>
              <label>
                Model overrides (JSON)
                <textarea
                  rows={8}
                  name="model"
                  defaultValue={format(data.settings.model)}
                />
              </label>
              {submitButton("Save settings")}
            </form>
          )}
        </section>
      )}
    </div>
  );
}

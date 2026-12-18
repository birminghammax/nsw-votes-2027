/** GET /api/admin returns the console state. GET /api/admin/backup exports a
 * consistent logical backup. POST /api/admin accepts JSON, with x-nsw-admin: 1
 * and same-origin Origin. Successful commands return {message:string}.
 * Source, settings, review, publish and restore are synchronous transactions.
 * The remaining commands enqueue admin_jobs for the private Python runner.
 */
export type Job =
  | { action: "poll"; source: string; poll: Record<string, unknown> }
  | {
      action: "upload";
      source: string;
      format: "csv" | "xlsx" | "pdf";
      base64: string;
    }
  | { action: "preview" };
export type Command =
  | Job
  | {
      action: "source";
      name: string;
      category: string;
      homepage: string | null;
      enabled: boolean;
      access_method: string;
      access_tier: string;
      min_interval_seconds: number | null;
      extraction_config: Record<string, unknown>;
    }
  | {
      action: "settings";
      paused: boolean;
      email_enabled: boolean;
      threshold_pp: number;
      model: Record<string, unknown>;
    }
  | {
      action: "review";
      poll_id: string;
      revision: number;
      tier: string;
      reason: string;
      duplicate_of?: string;
    }
  | { action: "publish" | "restore"; forecast_id: string; reason: string };

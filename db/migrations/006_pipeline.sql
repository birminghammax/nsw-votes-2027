BEGIN;
SET LOCAL search_path = votes, pg_catalog;

CREATE TABLE source_cache (
 source_id bigint PRIMARY KEY REFERENCES sources,
 url text NOT NULL, config_hash sha256 NOT NULL, digest sha256 NOT NULL,
 etag text, modified text
);
CREATE TABLE discovery_queue (
 url text PRIMARY KEY, title text NOT NULL, found_at timestamptz NOT NULL DEFAULT now(),
 source_id bigint REFERENCES sources, tier quality NOT NULL DEFAULT 'PROVISIONAL'
);
CREATE TABLE staged_returns (
 retrieval_id bigint PRIMARY KEY REFERENCES retrievals,
 election text NOT NULL REFERENCES elections, candidate_csv text NOT NULL
);
CREATE TABLE pipeline_runs (
 slot text PRIMARY KEY, started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 finished_at timestamptz, outcome text CHECK(outcome IN ('success','failure','waiting'))
);
CREATE TABLE model_inputs (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 reviewed_by text NOT NULL CHECK(length(trim(reviewed_by))>0),
 reviewed_at timestamptz NOT NULL DEFAULT now(),
 snapshot jsonb NOT NULL CHECK(jsonb_typeof(snapshot)='object'),
 active boolean NOT NULL DEFAULT false
);
CREATE UNIQUE INDEX one_active_snapshot ON model_inputs(active) WHERE active;

-- Content-addressed, private replay objects. Keep their original serialisation.
CREATE TABLE pipeline_objects (
 digest sha256 PRIMARY KEY, payload bytea NOT NULL
);
CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON pipeline_objects
 FOR EACH STATEMENT EXECUTE FUNCTION deny_change();
CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON staged_returns
 FOR EACH STATEMENT EXECUTE FUNCTION deny_change();
COMMIT;

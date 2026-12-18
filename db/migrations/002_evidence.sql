BEGIN;
SET LOCAL search_path = votes, pg_catalog;

-- A wave survives changes to outlet, headline, fieldwork dates and estimates.
CREATE TABLE polls (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  pollster bigint NOT NULL REFERENCES sources,
  wave_key text NOT NULL,
  jurisdiction text NOT NULL CHECK (jurisdiction='NSW_STATE'),
  house chamber NOT NULL,
  boundary_code text,
  district text,
  FOREIGN KEY (boundary_code,district) REFERENCES electorates MATCH FULL,
  CHECK (house='ASSEMBLY' OR district IS NULL),
  UNIQUE(pollster,wave_key,house)
);
CREATE TABLE poll_revisions (
  poll_id bigint REFERENCES polls,
  revision integer CHECK (revision > 0),
  previous integer GENERATED ALWAYS AS (CASE WHEN revision>1 THEN revision-1 END) STORED,
  recorded_at timestamptz NOT NULL DEFAULT now(),
  published_at timestamptz,
  field_start date,
  field_end date,
  sample_size integer CHECK (sample_size > 0),
  effective_size numeric CHECK (effective_size > 0 AND effective_size < 'Infinity'::numeric),
  sponsor text,
  mode text,
  population text,
  weighting text,
  undecided_method text,
  preference_method text,
  overlap_group text,
  questions jsonb,
  estimates jsonb NOT NULL CHECK (jsonb_typeof(estimates)='object' AND estimates <> '{}'),
  parser_version text NOT NULL,
  change_reason text NOT NULL,
  primary_retrieval bigint NOT NULL REFERENCES retrievals,
  PRIMARY KEY(poll_id,revision),
  FOREIGN KEY(poll_id,previous) REFERENCES poll_revisions(poll_id,revision),
  CHECK (field_end >= field_start)
);
-- Each question has its own denominator. Do not force rounded or partial totals to 100.
CREATE FUNCTION validate_estimates() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE metric text; series jsonb; v jsonb;
BEGIN
  FOR metric,series IN SELECT * FROM jsonb_each(NEW.estimates) LOOP
    IF metric NOT IN ('primary','2pp','2cp','3pp','preferred_premier','approval',
                      'disapproval','net_approval','undecided','exhaustion')
       OR jsonb_typeof(series)<>'object' OR series='{}' THEN
      RAISE EXCEPTION 'Invalid estimate series %',metric;
    END IF;
    FOR v IN SELECT value FROM jsonb_each(series) LOOP
      IF v <> 'null' AND (jsonb_typeof(v)<>'number' OR v::numeric > 1 OR
         v::numeric < CASE WHEN metric='net_approval' THEN -1 ELSE 0 END) THEN
        RAISE EXCEPTION 'Invalid share for %',metric;
      END IF;
    END LOOP;
  END LOOP;
  RETURN NEW;
END $$;
CREATE TRIGGER valid_shares BEFORE INSERT ON poll_revisions
FOR EACH ROW EXECUTE FUNCTION validate_estimates();

CREATE TABLE poll_links (
  poll_id bigint,
  revision integer,
  url text,
  retrieval_id bigint REFERENCES retrievals,
  relationship text NOT NULL,
  PRIMARY KEY(poll_id,revision,url),
  FOREIGN KEY(poll_id,revision) REFERENCES poll_revisions
);
CREATE TABLE reviews (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  poll_id bigint NOT NULL,
  revision integer NOT NULL,
  tier quality NOT NULL,
  reviewer text NOT NULL,
  reason text NOT NULL,
  reviewed_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY(poll_id,revision) REFERENCES poll_revisions,
  UNIQUE(id,poll_id,tier)
);
CREATE INDEX review_history ON reviews(poll_id,revision,reviewed_at DESC,id DESC);
CREATE TABLE audit_log (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  happened_at timestamptz NOT NULL DEFAULT now(),
  actor text NOT NULL,
  action text NOT NULL,
  entity text NOT NULL,
  entity_key text NOT NULL,
  details jsonb
);
CREATE FUNCTION deny_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% is append-only',TG_TABLE_NAME;
END $$;
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['retrievals','polls','poll_revisions','poll_links','reviews',
      'audit_log','results','candidate_results','transfers','abs_demographics'] LOOP
    EXECUTE format('CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON %I
                    FOR EACH STATEMENT EXECUTE FUNCTION deny_change()',t);
  END LOOP;
END $$;
COMMIT;

BEGIN;
SET LOCAL search_path = votes, pg_catalog;

CREATE TABLE forecasts (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  election text NOT NULL REFERENCES elections,
  house chamber NOT NULL,
  kind text NOT NULL CHECK (kind IN ('POLLING_AVERAGE','NOWCAST','ELECTION_DAY','SCENARIO')),
  as_of timestamptz NOT NULL,
  calculated_at timestamptz NOT NULL DEFAULT now(),
  model_version text NOT NULL,
  seed bigint NOT NULL,
  manifest_key text NOT NULL,
  manifest_hash sha256 NOT NULL,
  assumptions jsonb,
  statewide jsonb NOT NULL CHECK (jsonb_typeof(statewide)='object'),
  UNIQUE(id,election,house),
  CHECK (as_of <= calculated_at),
  CHECK (kind <> 'SCENARIO' OR assumptions IS NOT NULL)
);
CREATE INDEX forecast_history ON forecasts(election,house,kind,as_of DESC);
CREATE TABLE forecast_polls (
  forecast_id bigint REFERENCES forecasts,
  poll_id bigint,
  review_id bigint NOT NULL,
  tier quality NOT NULL DEFAULT 'VERIFIED' CHECK (tier='VERIFIED'),
  weight fraction NOT NULL,
  PRIMARY KEY(forecast_id,poll_id),
  FOREIGN KEY(review_id,poll_id,tier) REFERENCES reviews(id,poll_id,tier)
);
-- One compressed draw matrix per run. Integer counts avoid rounding drift.
CREATE TABLE simulations (
  forecast_id bigint PRIMARY KEY REFERENCES forecasts,
  draws integer NOT NULL CHECK (draws >= 50000),
  object_key text NOT NULL,
  digest sha256 NOT NULL,
  labor_majorities tally NOT NULL,
  coalition_majorities tally NOT NULL,
  other_majorities tally NOT NULL,
  hung tally NOT NULL,
  seat_distribution jsonb NOT NULL,
  CHECK (labor_majorities::bigint + coalition_majorities + other_majorities + hung = draws)
);
CREATE TABLE electorate_forecasts (
  forecast_id bigint,
  contest_id bigint,
  election text NOT NULL,
  house chamber NOT NULL DEFAULT 'ASSEMBLY' CHECK (house='ASSEMBLY'),
  win_probabilities jsonb NOT NULL,
  tcp_pairs jsonb,
  exhaustion fraction,
  primary_estimates jsonb,
  margin_intervals jsonb,
  evidence_note text,
  tipping_probability fraction,
  PRIMARY KEY(forecast_id,contest_id),
  FOREIGN KEY(forecast_id,election,house) REFERENCES forecasts(id,election,house),
  FOREIGN KEY(contest_id,election,house) REFERENCES contests(id,election,house)
);
CREATE FUNCTION check_winners() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE total numeric := 0; v jsonb;
BEGIN
  FOR v IN SELECT value FROM jsonb_each(NEW.win_probabilities) LOOP
    IF jsonb_typeof(v)<>'number' OR v::numeric NOT BETWEEN 0 AND 1 THEN
      RAISE EXCEPTION 'Invalid win probability';
    END IF;
    total := total + v::numeric;
  END LOOP;
  IF total <> 1 THEN RAISE EXCEPTION 'Win probabilities must sum to one'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER valid_winners BEFORE INSERT ON electorate_forecasts
FOR EACH ROW EXECUTE FUNCTION check_winners();

CREATE TABLE publications (
  forecast_id bigint PRIMARY KEY REFERENCES forecasts,
  published_at timestamptz NOT NULL DEFAULT now(),
  snapshot_key text NOT NULL UNIQUE,
  digest sha256 NOT NULL
);
CREATE TABLE weekly_reports (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  week_start date NOT NULL CHECK (extract(isodow FROM week_start)=1),
  forecast_id bigint NOT NULL REFERENCES publications,
  template_version text NOT NULL,
  body text NOT NULL,
  comparisons jsonb NOT NULL CHECK (jsonb_typeof(comparisons)='array'
                                    AND jsonb_array_length(comparisons)=12),
  verified_at timestamptz NOT NULL,
  published_at timestamptz CHECK (published_at >= verified_at),
  supersedes bigint REFERENCES weekly_reports
);

CREATE FUNCTION guard_snapshot() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, votes AS $$
DECLARE f forecasts%ROWTYPE;
BEGIN
  SELECT * INTO STRICT f FROM forecasts WHERE id=NEW.forecast_id FOR UPDATE;
  IF EXISTS (SELECT FROM publications WHERE forecast_id=f.id) THEN
    RAISE EXCEPTION 'Forecast already published';
  END IF;
  IF TG_TABLE_NAME='forecast_polls' THEN
    IF NOT EXISTS (
      SELECT FROM reviews r JOIN poll_revisions v USING(poll_id,revision)
      JOIN polls p ON p.id=r.poll_id
      WHERE r.id=NEW.review_id AND p.house=f.house AND v.published_at <= f.as_of
        AND r.id=(SELECT latest.id FROM reviews latest WHERE latest.poll_id=p.id
                  ORDER BY latest.revision DESC, latest.reviewed_at DESC, latest.id DESC LIMIT 1)
    ) THEN RAISE EXCEPTION 'Ineligible poll or unavailable at cut-off'; END IF;
  ELSIF TG_TABLE_NAME='publications' THEN
    IF f.house <> 'ASSEMBLY' OR f.kind='SCENARIO' OR NEW.published_at < f.calculated_at THEN
      RAISE EXCEPTION 'Not a publishable Assembly forecast';
    END IF;
    IF f.kind='POLLING_AVERAGE' THEN
      IF NOT EXISTS (SELECT FROM forecast_polls WHERE forecast_id=f.id AND weight>0)
        OR EXISTS (SELECT FROM simulations WHERE forecast_id=f.id)
        OR EXISTS (SELECT FROM electorate_forecasts WHERE forecast_id=f.id) THEN
        RAISE EXCEPTION 'Average requires polls only';
      END IF;
    ELSIF NOT EXISTS (SELECT FROM simulations WHERE forecast_id=f.id)
       OR (SELECT count(*) FROM electorate_forecasts WHERE forecast_id=f.id) <> 93
       OR (SELECT count(*) FROM contests WHERE election=f.election AND house=f.house) <> 93 THEN
      RAISE EXCEPTION 'Expected simulations and 93 districts';
    END IF;
  END IF;
  RETURN NEW;
END $$;
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['forecasts','forecast_polls','simulations','electorate_forecasts',
                           'publications','weekly_reports'] LOOP
    EXECUTE format('CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON %I
                    FOR EACH STATEMENT EXECUTE FUNCTION deny_change()',t);
    IF t NOT IN ('forecasts','weekly_reports') THEN
      EXECUTE format('CREATE TRIGGER snapshot_guard BEFORE INSERT ON %I
                      FOR EACH ROW EXECUTE FUNCTION guard_snapshot()',t);
    END IF;
  END LOOP;
END $$;
COMMIT;

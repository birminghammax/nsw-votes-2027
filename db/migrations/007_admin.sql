BEGIN;
SET LOCAL search_path = votes, pg_catalog;

CREATE INDEX public_publications_by_time ON publications(published_at DESC);
CREATE INDEX source_checks ON retrievals(source_id,id DESC) WHERE method='WEB';
CREATE INDEX reviews_by_revision ON reviews(poll_id,revision DESC,reviewed_at DESC,id DESC);
CREATE INDEX public_polls_by_release ON poll_revisions(published_at DESC);

CREATE TABLE admin_settings (
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 paused boolean NOT NULL DEFAULT false,
 email_enabled boolean NOT NULL DEFAULT true,
 threshold_pp numeric CHECK(threshold_pp > 0 AND threshold_pp <= 100),
 model jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(model)='object')
);
INSERT INTO admin_settings DEFAULT VALUES;
CREATE TABLE archive_mirrors (
 digest sha256 REFERENCES pipeline_objects, destination text,
 copied_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(digest,destination)
);

CREATE TABLE admin_jobs (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 actor text NOT NULL CHECK(length(trim(actor)) > 0),
 payload jsonb NOT NULL CHECK(payload->>'action' IN ('preview','poll','upload')),
 status text NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','done','failed')),
 created_at timestamptz NOT NULL DEFAULT now(),
 finished_at timestamptz,
 result jsonb
);
CREATE INDEX pending_admin_jobs ON admin_jobs(id) WHERE status='queued';

CREATE FUNCTION check_review() RETURNS trigger LANGUAGE plpgsql
 SET search_path=pg_catalog,votes AS $$
BEGIN
 IF NEW.tier='VERIFIED' AND EXISTS(
   SELECT FROM poll_revisions v WHERE v.poll_id=NEW.poll_id AND v.revision=NEW.revision
   AND (v.parser_version='manual-v1' OR v.parser_version LIKE 'web-%')
   AND (v.published_at IS NULL OR v.published_at>now() OR v.field_start IS NULL
        OR v.field_end IS NULL OR v.sample_size IS NULL OR v.mode IS NULL OR v.population IS NULL
        OR v.questions->>'questionnaire' IS NULL OR (v.questions->>'partial')::boolean
        OR jsonb_path_exists(v.estimates,'$.*.* ? (@ == null)')
        OR NOT EXISTS(SELECT FROM retrievals t WHERE t.id=v.primary_retrieval
                      AND t.url IS NOT NULL AND t.tier IN ('VERIFIED','PROVISIONAL'))))
 THEN RAISE EXCEPTION 'Incomplete evidence requires a corrected disclosure'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER review_disclosure BEFORE INSERT ON reviews
 FOR EACH ROW EXECUTE FUNCTION check_review();

-- Drafts are deliberately outside publications. Only the publisher may
-- insert a complete batch, with the exact keys computed by the model runner.
CREATE TABLE draft_products (
 forecast_id bigint PRIMARY KEY REFERENCES forecasts,
 batch bigint NOT NULL REFERENCES admin_jobs,
 snapshot_key text NOT NULL UNIQUE,
 digest sha256 NOT NULL REFERENCES pipeline_objects
);
CREATE TABLE forecast_activations (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 activated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 election_day bigint NOT NULL REFERENCES publications,
 nowcast bigint NOT NULL REFERENCES publications,
 polling_average bigint NOT NULL REFERENCES publications
);
CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON forecast_activations
 FOR EACH STATEMENT EXECUTE FUNCTION deny_change();
CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON draft_products
 FOR EACH STATEMENT EXECUTE FUNCTION deny_change();

CREATE FUNCTION activate_forecast(target bigint, operation text, actor_name text, rationale text)
RETURNS void LANGUAGE plpgsql SET search_path=pg_catalog,votes AS $$
DECLARE
 cutoff timestamptz;
 job bigint;
 members bigint[];
 current_nowcast bigint;
 current_average bigint;
BEGIN
 IF operation IS NULL OR operation NOT IN ('publish','restore')
    OR coalesce(length(trim(actor_name)),0)=0 OR coalesce(length(trim(rationale)),0)=0 THEN
    RAISE EXCEPTION 'Missing activation details';
 END IF;
 LOCK TABLE publications IN SHARE ROW EXCLUSIVE MODE;
 SELECT as_of INTO STRICT cutoff FROM forecasts WHERE id=target
   AND kind='ELECTION_DAY' AND election='2027' AND house='ASSEMBLY' AND NOT synthetic;
 SELECT batch INTO job FROM draft_products WHERE forecast_id=target;
 SELECT array_agg(f.id),max(f.id) FILTER(WHERE f.kind='NOWCAST'),
        max(f.id) FILTER(WHERE f.kind='POLLING_AVERAGE')
 INTO members,current_nowcast,current_average
 FROM forecasts f LEFT JOIN draft_products d ON d.forecast_id=f.id
 WHERE f.as_of=cutoff AND f.house='ASSEMBLY' AND f.election='2027'
   AND NOT f.synthetic AND f.kind<>'SCENARIO' AND d.batch IS NOT DISTINCT FROM job
   AND (job IS NOT NULL OR EXISTS(SELECT FROM publications p WHERE p.forecast_id=f.id));
 IF cardinality(members) IS DISTINCT FROM 3 OR current_nowcast IS NULL OR current_average IS NULL
    OR NOT (target=ANY(members)) THEN RAISE EXCEPTION 'Incomplete forecast batch'; END IF;
 IF operation='publish' THEN
   IF job IS NULL OR EXISTS(SELECT FROM publications WHERE forecast_id=ANY(members))
      OR EXISTS(SELECT FROM publications p JOIN forecasts f ON f.id=p.forecast_id
                WHERE f.election='2027' AND f.kind='ELECTION_DAY' AND f.as_of>=cutoff)
      OR EXISTS(SELECT FROM forecast_polls fp WHERE fp.forecast_id=ANY(members)
                AND fp.review_id IS DISTINCT FROM (SELECT id FROM reviews r WHERE r.poll_id=fp.poll_id
                    ORDER BY revision DESC,reviewed_at DESC,id DESC LIMIT 1)) THEN
     RAISE EXCEPTION 'Missing, superseded or stale preview';
   END IF;
   IF EXISTS(SELECT FROM draft_products d JOIN pipeline_objects o ON d.digest=o.digest
             WHERE d.batch=job AND encode(sha256(o.payload),'hex')<>d.digest) THEN
     RAISE EXCEPTION 'Preview digest mismatch';
   END IF;
   INSERT INTO publications(forecast_id,published_at,snapshot_key,digest)
     SELECT forecast_id,clock_timestamp(),snapshot_key,digest FROM draft_products WHERE batch=job;
 END IF;
 IF (SELECT count(*) FROM publications WHERE forecast_id=ANY(members)
      AND published_at<=clock_timestamp())<>3 THEN RAISE EXCEPTION 'Unpublished batch'; END IF;
 INSERT INTO forecast_activations(election_day,nowcast,polling_average)
   VALUES(target,current_nowcast,current_average);
 INSERT INTO audit_log(actor,action,entity,entity_key,details)
   VALUES(actor_name,operation,'forecast',target::text,jsonb_build_object('reason',rationale));
END $$;

-- New autonomous publications supersede the last operator selection.
CREATE VIEW active_override AS
 SELECT election_day::text, nowcast::text, polling_average::text
 FROM forecast_activations a
 WHERE NOT EXISTS(SELECT FROM publications p JOIN forecasts f ON f.id=p.forecast_id
                  WHERE p.published_at>a.activated_at AND p.published_at<=now()
                  AND f.election='2027' AND f.kind='ELECTION_DAY' AND f.house='ASSEMBLY')
 ORDER BY a.id DESC LIMIT 1;
REVOKE ALL ON FUNCTION activate_forecast(bigint,text,text,text) FROM PUBLIC;
COMMIT;

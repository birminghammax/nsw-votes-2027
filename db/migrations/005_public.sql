BEGIN;
SET LOCAL search_path = votes, pg_catalog;
ALTER TABLE forecasts ADD COLUMN synthetic boolean NOT NULL DEFAULT false;

CREATE TABLE localities (
 boundary_code text, district text, suburb text, postcode text CHECK(postcode ~ '^[0-9]{4}$'),
 retrieval_id bigint REFERENCES retrievals,
 PRIMARY KEY(boundary_code,district,suburb,postcode,retrieval_id),
 FOREIGN KEY(boundary_code,district) REFERENCES electorates
);
CREATE TABLE public_events (
 event_day date, label text, retrieval_id bigint REFERENCES retrievals,
 PRIMARY KEY(event_day,label,retrieval_id)
);
-- Optional compact public projection of the archived winner matrix, one byte per seat.
CREATE TABLE public_draws (
 forecast_id bigint PRIMARY KEY REFERENCES simulations,
 districts text[] NOT NULL CHECK(cardinality(districts)=93),
 blocs text[] NOT NULL CHECK(cardinality(blocs) BETWEEN 2 AND 256),
 winners bytea NOT NULL
);
CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON public_draws
 FOR EACH STATEMENT EXECUTE FUNCTION deny_change();
CREATE FUNCTION check_public_draws() RETURNS trigger LANGUAGE plpgsql
 SET search_path=pg_catalog,votes AS $$
DECLARE expected text[]; n integer;
BEGIN
 SELECT s.draws INTO STRICT n FROM forecasts f JOIN simulations s ON f.id=s.forecast_id
 WHERE f.id=NEW.forecast_id AND kind='ELECTION_DAY' AND election='2027' FOR UPDATE OF f;
 SELECT array_agg(district ORDER BY district) INTO expected FROM contests
 WHERE election='2027' AND house='ASSEMBLY';
 IF EXISTS (SELECT FROM publications WHERE forecast_id=NEW.forecast_id)
 OR octet_length(NEW.winners) <> 93*n
 OR array(SELECT DISTINCT unnest(NEW.districts) ORDER BY 1) IS DISTINCT FROM expected
 OR cardinality(NEW.blocs) <> (SELECT count(DISTINCT b) FROM unnest(NEW.blocs) b)
 THEN RAISE EXCEPTION 'Invalid or already published draw matrix'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER validate_draws BEFORE INSERT ON public_draws
 FOR EACH ROW EXECUTE FUNCTION check_public_draws();
COMMIT;

BEGIN;
SET LOCAL search_path = votes, pg_catalog;

-- The twenty organisations are seeded by 001. Preserve operator decisions on upgrade.
ALTER TABLE sources
  ADD COLUMN access_method text NOT NULL DEFAULT 'MANUAL_UPLOAD'
    CHECK (access_method IN ('MANUAL_UPLOAD','PUBLIC_WEB','PUBLIC_FILE','BLOCKED')),
  ADD COLUMN extraction_config jsonb NOT NULL DEFAULT
    '{"parser":null,"selector":null,"field_map":{},"version":null}'
    CHECK (jsonb_typeof(extraction_config)='object');
UPDATE sources SET access_method='PUBLIC_WEB' WHERE enabled;
UPDATE sources SET access_notes='Authorised manual files only. Review terms before automation.'
  WHERE access_notes IS NULL AND NOT enabled;
UPDATE sources SET homepage='https://www.abs.gov.au/census/find-census-data/datapacks'
  WHERE name='ABS' AND homepage IS NULL;
UPDATE sources SET homepage='https://elections.nsw.gov.au/elections/past-results/state-election-results'
  WHERE name='NSW Electoral Commission' AND homepage IS NULL;
ALTER TABLE sources ADD CHECK (NOT enabled OR access_method IN ('PUBLIC_FILE','PUBLIC_WEB'));

CREATE TABLE district_geometries (
  retrieval_id bigint REFERENCES retrievals,
  boundary_code text,
  district text,
  geometry jsonb NOT NULL CHECK (geometry->>'type' IN ('Polygon','MultiPolygon')),
  PRIMARY KEY(retrieval_id,boundary_code,district),
  FOREIGN KEY(boundary_code,district) REFERENCES electorates
);
CREATE TABLE intake (
  retrieval_id bigint PRIMARY KEY REFERENCES retrievals,
  kind text NOT NULL CHECK (kind IN ('poll','results','boundaries','census')),
  tier quality NOT NULL,
  reason text NOT NULL,
  poll_id bigint,
  revision integer,
  FOREIGN KEY(poll_id,revision) REFERENCES poll_revisions MATCH FULL,
  CHECK (kind='poll' OR poll_id IS NULL)
);
ALTER TABLE poll_revisions ADD COLUMN content_hash sha256;
CREATE INDEX retrieval_digest ON retrievals(source_id,digest);
CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON intake
  FOR EACH STATEMENT EXECUTE FUNCTION deny_change();
CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON district_geometries
  FOR EACH STATEMENT EXECUTE FUNCTION deny_change();
COMMIT;

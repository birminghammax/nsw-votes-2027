BEGIN;
CREATE SCHEMA votes;
REVOKE ALL ON SCHEMA votes FROM PUBLIC;
SET LOCAL search_path = votes, pg_catalog;

CREATE DOMAIN fraction AS numeric CHECK (VALUE BETWEEN 0 AND 1);
CREATE DOMAIN tally AS integer CHECK (VALUE >= 0);
CREATE DOMAIN sha256 AS text CHECK (VALUE ~ '^[0-9a-f]{64}$');
CREATE TYPE quality AS ENUM ('VERIFIED','PROVISIONAL','RESTRICTED','QUARANTINED','EXCLUDED');
CREATE TYPE chamber AS ENUM ('ASSEMBLY','COUNCIL');

CREATE TABLE sources (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text UNIQUE NOT NULL,
  category text NOT NULL,
  homepage text,
  access_tier quality NOT NULL DEFAULT 'PROVISIONAL',
  enabled boolean NOT NULL DEFAULT false,
  access_notes text,
  min_interval_seconds integer CHECK (min_interval_seconds > 0),
  last_checked_at timestamptz,
  CHECK (NOT enabled OR (homepage IS NOT NULL AND access_tier = 'VERIFIED'
    AND min_interval_seconds IS NOT NULL))
);
INSERT INTO sources (category,name) VALUES
  ('pollster','YouGov'),
  ('pollster','Essential'),
  ('pollster','Roy Morgan'),
  ('pollster','RedBridge'),
  ('pollster','DemosAU'),
  ('pollster','Resolve'),
  ('pollster','Freshwater'),
  ('pollster','Focaldata'),
  ('analysis','Poll Bludger'),
  ('analysis','Kevin Bonham'),
  ('analysis','Antony Green'),
  ('analysis','Tally Room'),
  ('media','Guardian Australia'),
  ('media','ABC'),
  ('official','NSW Electoral Commission'),
  ('official','NSW Parliament'),
  ('official','ABS'),
  ('official','AEC'),
  ('official','NSW Open Data'),
  ('standards','Australian Polling Council');

CREATE TABLE retrievals (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_id bigint NOT NULL REFERENCES sources,
  retrieved_at timestamptz NOT NULL DEFAULT now(),
  url text,
  method text NOT NULL CHECK (method IN ('WEB','UPLOAD')),
  http_status integer CHECK (http_status BETWEEN 100 AND 599),
  media_type text,
  object_key text,
  digest sha256,
  tier quality NOT NULL,
  error_detail text,
  CHECK (method = 'UPLOAD' OR url IS NOT NULL),
  CHECK (object_key IS NULL OR digest IS NOT NULL),
  CHECK (tier <> 'VERIFIED' OR digest IS NOT NULL)
);
CREATE INDEX retrieval_history ON retrievals(source_id,retrieved_at DESC);

CREATE TABLE boundary_sets (
  code text PRIMARY KEY,
  authority_url text NOT NULL,
  geometry_source bigint REFERENCES retrievals,
  district_count integer NOT NULL CHECK (district_count > 0)
);
CREATE TABLE electorates (
  boundary_code text REFERENCES boundary_sets,
  name text,
  official_code text,
  region text,
  geojson_key text,
  PRIMARY KEY(boundary_code,name),
  UNIQUE(boundary_code,official_code)
);
INSERT INTO boundary_sets(code,authority_url,district_count) VALUES
  ('NSW-2021','https://elections.nsw.gov.au/elections/how-voting-works/electoral-boundaries',93);
-- Names only, from the A-Z index cited in docs/electoral-parameters.md.
INSERT INTO electorates(boundary_code,name) VALUES
  ('NSW-2021','Albury'),
  ('NSW-2021','Auburn'),
  ('NSW-2021','Badgerys Creek'),
  ('NSW-2021','Ballina'),
  ('NSW-2021','Balmain'),
  ('NSW-2021','Bankstown'),
  ('NSW-2021','Barwon'),
  ('NSW-2021','Bathurst'),
  ('NSW-2021','Bega'),
  ('NSW-2021','Blacktown'),
  ('NSW-2021','Blue Mountains'),
  ('NSW-2021','Cabramatta'),
  ('NSW-2021','Camden'),
  ('NSW-2021','Campbelltown'),
  ('NSW-2021','Canterbury'),
  ('NSW-2021','Castle Hill'),
  ('NSW-2021','Cessnock'),
  ('NSW-2021','Charlestown'),
  ('NSW-2021','Clarence'),
  ('NSW-2021','Coffs Harbour'),
  ('NSW-2021','Coogee'),
  ('NSW-2021','Cootamundra'),
  ('NSW-2021','Cronulla'),
  ('NSW-2021','Davidson'),
  ('NSW-2021','Drummoyne'),
  ('NSW-2021','Dubbo'),
  ('NSW-2021','East Hills'),
  ('NSW-2021','Epping'),
  ('NSW-2021','Fairfield'),
  ('NSW-2021','Gosford'),
  ('NSW-2021','Goulburn'),
  ('NSW-2021','Granville'),
  ('NSW-2021','Hawkesbury'),
  ('NSW-2021','Heathcote'),
  ('NSW-2021','Heffron'),
  ('NSW-2021','Holsworthy'),
  ('NSW-2021','Hornsby'),
  ('NSW-2021','Keira'),
  ('NSW-2021','Kellyville'),
  ('NSW-2021','Kiama'),
  ('NSW-2021','Kogarah'),
  ('NSW-2021','Lake Macquarie'),
  ('NSW-2021','Lane Cove'),
  ('NSW-2021','Leppington'),
  ('NSW-2021','Lismore'),
  ('NSW-2021','Liverpool'),
  ('NSW-2021','Londonderry'),
  ('NSW-2021','Macquarie Fields'),
  ('NSW-2021','Maitland'),
  ('NSW-2021','Manly'),
  ('NSW-2021','Maroubra'),
  ('NSW-2021','Miranda'),
  ('NSW-2021','Monaro'),
  ('NSW-2021','Mount Druitt'),
  ('NSW-2021','Murray'),
  ('NSW-2021','Myall Lakes'),
  ('NSW-2021','Newcastle'),
  ('NSW-2021','Newtown'),
  ('NSW-2021','North Shore'),
  ('NSW-2021','Northern Tablelands'),
  ('NSW-2021','Oatley'),
  ('NSW-2021','Orange'),
  ('NSW-2021','Oxley'),
  ('NSW-2021','Parramatta'),
  ('NSW-2021','Penrith'),
  ('NSW-2021','Pittwater'),
  ('NSW-2021','Port Macquarie'),
  ('NSW-2021','Port Stephens'),
  ('NSW-2021','Prospect'),
  ('NSW-2021','Riverstone'),
  ('NSW-2021','Rockdale'),
  ('NSW-2021','Ryde'),
  ('NSW-2021','Shellharbour'),
  ('NSW-2021','South Coast'),
  ('NSW-2021','Strathfield'),
  ('NSW-2021','Summer Hill'),
  ('NSW-2021','Swansea'),
  ('NSW-2021','Sydney'),
  ('NSW-2021','Tamworth'),
  ('NSW-2021','Terrigal'),
  ('NSW-2021','The Entrance'),
  ('NSW-2021','Tweed'),
  ('NSW-2021','Upper Hunter'),
  ('NSW-2021','Vaucluse'),
  ('NSW-2021','Wagga Wagga'),
  ('NSW-2021','Wahroonga'),
  ('NSW-2021','Wakehurst'),
  ('NSW-2021','Wallsend'),
  ('NSW-2021','Willoughby'),
  ('NSW-2021','Winston Hills'),
  ('NSW-2021','Wollondilly'),
  ('NSW-2021','Wollongong'),
  ('NSW-2021','Wyong');

CREATE TABLE elections (
  code text PRIMARY KEY,
  election_year smallint NOT NULL,
  polling_day date,
  by_election boolean NOT NULL DEFAULT false,
  CHECK (extract(year FROM polling_day) = election_year)
);
INSERT INTO elections(code,election_year,polling_day) VALUES
  ('2011',2011,NULL), ('2015',2015,NULL), ('2019',2019,NULL),
  ('2023',2023,NULL), ('2027',2027,'2027-03-13');

-- One contest per district, or one statewide multi-member Council contest.
CREATE TABLE contests (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  election text NOT NULL REFERENCES elections,
  house chamber NOT NULL,
  boundary_code text,
  district text,
  vacancies integer NOT NULL CHECK (vacancies > 0),
  FOREIGN KEY (boundary_code,district) REFERENCES electorates MATCH FULL,
  UNIQUE NULLS NOT DISTINCT (election,house,district),
  UNIQUE (id,election,house),
  CHECK ((house='ASSEMBLY' AND district IS NOT NULL AND vacancies=1)
      OR (house='COUNCIL' AND district IS NULL AND vacancies>1))
);
INSERT INTO contests(election,house,boundary_code,district,vacancies)
SELECT code,'ASSEMBLY',boundary_code,name,1 FROM elections CROSS JOIN electorates
WHERE code IN ('2023','2027');
INSERT INTO contests(election,house,vacancies) VALUES ('2027','COUNCIL',21);

CREATE TABLE parties (
  code text PRIMARY KEY,
  name text NOT NULL,
  bloc text
);
CREATE TABLE candidates (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  contest_id bigint NOT NULL REFERENCES contests,
  full_name text NOT NULL,
  party text REFERENCES parties,
  incumbent boolean,
  ballot_position integer CHECK (ballot_position > 0),
  group_code text,
  source_id bigint NOT NULL REFERENCES retrievals,
  UNIQUE (contest_id,id)
);
CREATE TABLE results (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  contest_id bigint NOT NULL REFERENCES contests,
  retrieval_id bigint NOT NULL REFERENCES retrievals,
  available_at timestamptz NOT NULL,
  finalised boolean NOT NULL,
  enrolled tally,
  formal tally,
  informal tally,
  exhausted tally,
  UNIQUE (contest_id,id),
  UNIQUE (contest_id,retrieval_id),
  CHECK (exhausted <= formal)
);
CREATE TABLE candidate_results (
  contest_id bigint NOT NULL,
  result_id bigint,
  candidate_id bigint,
  primary_votes tally,
  tcp_votes tally,
  tpp_votes tally,
  elected boolean,
  PRIMARY KEY (result_id,candidate_id),
  FOREIGN KEY (contest_id,result_id) REFERENCES results(contest_id,id),
  FOREIGN KEY (contest_id,candidate_id) REFERENCES candidates(contest_id,id)
);
CREATE TABLE transfers (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  contest_id bigint NOT NULL,
  result_id bigint NOT NULL,
  round_no integer NOT NULL CHECK (round_no > 0),
  from_candidate bigint NOT NULL,
  to_candidate bigint, -- NULL only for exhausted ballots
  exhausted boolean NOT NULL,
  votes numeric NOT NULL CHECK (votes >= 0 AND votes < 'Infinity'::numeric),
  FOREIGN KEY (contest_id,result_id) REFERENCES results(contest_id,id),
  FOREIGN KEY (contest_id,from_candidate) REFERENCES candidates(contest_id,id),
  FOREIGN KEY (contest_id,to_candidate) REFERENCES candidates(contest_id,id),
  CHECK (exhausted = (to_candidate IS NULL)),
  CHECK (from_candidate <> to_candidate)
);
CREATE TABLE abs_demographics (
  boundary_code text,
  district text,
  census_year smallint,
  variable text,
  unit text NOT NULL,
  value numeric,
  geography_method text NOT NULL,
  available_at timestamptz NOT NULL,
  retrieval_id bigint REFERENCES retrievals,
  PRIMARY KEY(boundary_code,district,census_year,variable,retrieval_id),
  FOREIGN KEY(boundary_code,district) REFERENCES electorates
);
COMMIT;

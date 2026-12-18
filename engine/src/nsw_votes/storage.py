"""One transaction per authorised input. Use parameter binding in both backends."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import ssl
import subprocess
from urllib.parse import unquote, urlsplit


@contextmanager
def database(*, memory=False, postgres=False):
    if postgres:
        import pg8000.dbapi
        url = urlsplit(os.environ["DATABASE_URL"])
        connection = pg8000.dbapi.connect(user=unquote(url.username), password=unquote(url.password),
                                         host=url.hostname, port=url.port or 5432,
                                         database=url.path.lstrip("/"), ssl_context=ssl.create_default_context())
        cursor = connection.cursor()

        def query(sql, *args):
            cursor.execute(sql, args)
            return cursor.fetchall() if cursor.description else []

        try:
            query("SET LOCAL search_path = pg_catalog, votes")
            yield query
            connection.commit()
        finally:
            connection.close()
    else:
        script = Path(__file__).resolve().parents[3] / "db" / "local.mjs"
        with subprocess.Popen(["node", str(script), "--memory" if memory else "--local"],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                              encoding="utf-8") as proc:
            def query(sql, *args):
                print(json.dumps([sql, args]), file=proc.stdin, flush=True)
                reply = json.loads(proc.stdout.readline())
                if "error" in reply:
                    raise RuntimeError(reply["error"])
                return reply["rows"]

            try:
                query("SET LOCAL search_path = pg_catalog, votes")
                yield query
                query("COMMIT")
            finally:
                proc.stdin.close()


def save_results(q, rid, groups, year, available):
    from .official import RESULTS, require
    vintage = "NSW-2021" if year in ("2023", "2027") else "NSW-LA-" + year
    if vintage != "NSW-2021":
        q("INSERT INTO boundary_sets(code,authority_url,district_count) VALUES (%s,%s,93) ON CONFLICT DO NOTHING",
          vintage, RESULTS[year])
    for district, rows in groups.items():
        if vintage != "NSW-2021":
            q("INSERT INTO electorates(boundary_code,name) VALUES (%s,%s) ON CONFLICT DO NOTHING",
              vintage, district)
            q("""INSERT INTO contests(election,house,boundary_code,district,vacancies)
                 VALUES (%s,'ASSEMBLY',%s,%s,1) ON CONFLICT DO NOTHING""", year, vintage, district)
        contest = q("""SELECT id FROM contests WHERE election=%s AND boundary_code=%s
                       AND district=%s AND house='ASSEMBLY'""", year, vintage, district)
        require(contest, "district does not match election")
        cid = contest[0][0]
        first = rows[0]
        result = q("""INSERT INTO results(contest_id,retrieval_id,available_at,finalised,formal,informal,exhausted)
                      VALUES (%s,%s,%s,true,%s,%s,%s) RETURNING id""",
                   cid, rid, available, first["formal"], first["informal"], first["exhausted"])[0][0]
        for row in rows:
            party = row["party"] or None
            if party:
                q("INSERT INTO parties(code,name) VALUES (%s,%s) ON CONFLICT DO NOTHING", party, party)
            candidate = q("""INSERT INTO candidates(contest_id,full_name,party,source_id)
                             VALUES (%s,%s,%s,%s) RETURNING id""", cid, row["candidate"], party, rid)[0][0]
            q("""INSERT INTO candidate_results(contest_id,result_id,candidate_id,primary_votes,tcp_votes,elected)
                 VALUES (%s,%s,%s,%s,%s,%s)""", cid, result, candidate, row["primary"], row["tcp"], row["elected"])
    require(q("SELECT count(*)::int FROM contests WHERE election=%s AND house='ASSEMBLY'", year)[0][0] == 93,
            "unexpected historical district")


def save_census(q, rid, rows, available):
    from .official import ABS
    q("""INSERT INTO boundary_sets(code,authority_url,district_count)
         VALUES ('ABS-SED-2021',%s,93) ON CONFLICT DO NOTHING""", ABS)
    payload = json.dumps(rows)
    q("""INSERT INTO electorates(boundary_code,name,official_code)
         SELECT DISTINCT 'ABS-SED-2021', v->>1, v->>0 FROM jsonb_array_elements(%s::jsonb) v
         ON CONFLICT DO NOTHING""", payload)
    q("""INSERT INTO abs_demographics(boundary_code,district,census_year,variable,unit,value,
                                     geography_method,available_at,retrieval_id)
         SELECT 'ABS-SED-2021',v->>1,2021,v->>2,v->>3,(v->>4)::numeric,'ABS SED 2021 direct',%s,%s
         FROM jsonb_array_elements(%s::jsonb) v""", available, rid, payload)


def save_boundaries(q, rid, geometries):
    q("""INSERT INTO district_geometries(retrieval_id,boundary_code,district,geometry)
         SELECT %s,'NSW-2021',key,value FROM jsonb_each(%s::jsonb)""", rid, json.dumps(geometries))
    q("UPDATE boundary_sets SET geometry_source=%s WHERE code='NSW-2021'", rid)

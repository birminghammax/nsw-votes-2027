"""Publish all three products in the caller's single PostgreSQL transaction."""
from base64 import b64encode
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import platform
import zlib

import numpy as np

import model
from model.simulation import simulate
from scrapers.base import fingerprint


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def archive(q, payload):
    key = fingerprint(payload)
    q("""INSERT INTO pipeline_objects VALUES (%s,decode(%s,'base64'))
         ON CONFLICT DO NOTHING""", key, b64encode(payload).decode())
    return "pg/" + key, key


def inputs(q):
    rows = q("SELECT snapshot FROM model_inputs WHERE active AND reviewed_at<=now() FOR SHARE")
    if not rows:
        return None
    data = rows[0][0]
    if (data.get("demo") or data.get("synthetic") or
            data.get("election_day", "2027-03-13") != "2027-03-13"):
        raise ValueError("ineligible snapshot")
    data["as_of"] = q("SELECT to_json(now())")[0][0]
    data["polls"] = [r[0] for r in q("""
        WITH latest AS (
          SELECT DISTINCT ON (poll_id) * FROM reviews
          ORDER BY poll_id, revision DESC, reviewed_at DESC, id DESC
        )
        SELECT json_build_object('pollster',s.name,'wave',p.wave_key,'scope',p.jurisdiction,
          'house',p.house,'revision',v.revision,'review_id',r.id,'reviewed_at',r.reviewed_at,
          'tier',r.tier,'published_at',v.published_at,'field_end',v.field_end,'mode',v.mode,
          'estimates',v.estimates,'sample_size',v.sample_size,'effective_size',v.effective_size,
          'partial',v.questions->'partial','overlap_group',v.overlap_group)
        FROM latest r JOIN poll_revisions v USING(poll_id,revision)
        JOIN polls p ON p.id=r.poll_id JOIN sources s ON s.id=p.pollster
        WHERE r.tier='VERIFIED' AND p.house='ASSEMBLY' AND p.district IS NULL
          AND v.published_at BETWEEN '2023-01-01' AND now() AND v.field_end IS NOT NULL
          AND r.reviewed_at<=now() ORDER BY p.id""")]
    return data


def seats(q, fid, run, road):
    n = road["draws"]
    if len(run.blocs) > 256:
        raise ValueError("too many blocs")
    matrix = run.winners.astype("uint8").tobytes()
    key, sha = archive(q, zlib.compress(matrix))
    counts = road["counts"]
    q("""INSERT INTO simulations VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
      fid, n, key, sha, counts["Labor"], counts["Coalition"], counts["Other"],
      counts["Hung"], encode(road["seat_distribution"]))
    if run.kind == "ELECTION_DAY":
        q("""INSERT INTO public_draws VALUES (%s,ARRAY(SELECT json_array_elements_text(%s::json)),
             ARRAY(SELECT json_array_elements_text(%s::json)),decode(%s,'base64'))""",
          fid, encode(run.districts), encode(run.blocs), b64encode(matrix).decode())
    for i, district in enumerate(run.districts):
        seat = run.seats[district]
        primary, pairs = Counter(), Counter()
        for j, bloc in enumerate(seat["blocs"]):
            primary[bloc] += seat["primary"][j]
            for k, count in enumerate(seat["winner_runner_counts"][j]):
                if count:
                    labels = [seat["ids"][j], seat["ids"][k]]
                    pairs[" v ".join(sorted(map(str, labels)))] += count/n
        tip = sum(v[i] for v in road["tipping_counts"].values()) / n
        # Quantise by integer counts, assigning residual rounding to the modal bloc.
        wins = {b: round(v[i]*n) for b, v in road["win"].items()}
        units = {b: c*10**12//n for b, c in wins.items()}
        units[max(wins, key=wins.get)] += 10**12 - sum(units.values())
        win = {b: v/10**12 for b, v in units.items()}
        margin = np.quantile(run.margins[:, i], [.1, .5, .9])/2
        q("""INSERT INTO electorate_forecasts(forecast_id,contest_id,election,win_probabilities,
             tcp_pairs,exhaustion,primary_estimates,margin_intervals,tipping_probability)
             SELECT %s,id,election,%s,%s,%s,%s,%s,%s FROM contests
             WHERE election='2027' AND house='ASSEMBLY' AND district=%s""",
          fid, encode(win), encode(pairs), max(0, seat["exhaustion"]), encode(primary),
          encode({"margin":float(margin[1]), "uncertainty":float(margin[2]-margin[0])}),
          tip, district)
    return sha


def publish(q, *, preview_job=None):
    """Also protect callers that catch a failed publication inside a larger transaction."""
    q("SAVEPOINT publication_batch")
    try:
        return _publish(q, preview_job)
    except Exception:
        q("ROLLBACK TO SAVEPOINT publication_batch")
        raise
    finally:
        q("RELEASE SAVEPOINT publication_batch")


def _publish(q, preview_job):
    data = inputs(q)
    if not data or not data["polls"]:
        return False
    overrides = q("SELECT model FROM admin_settings")[0][0]
    data["config"] = {**data.get("config", {}), **overrides}
    cfg = model.Config(**data["config"])
    avg = model.polling_average(data["polls"], sorted(data["prior"]), model.instant(data["as_of"]), cfg)
    manifest = dict(inputs=data, config=asdict(cfg), python=platform.python_version(),
                    numpy=np.__version__, code={p.name:fingerprint(p.read_bytes())
                    for p in Path(model.__file__).parent.glob("*.py")})
    mean = dict(zip(avg["groups"], avg["mean"]))
    for kind in ("POLLING_AVERAGE", "NOWCAST", "ELECTION_DAY"):
        run = None if kind == "POLLING_AVERAGE" else simulate(data, kind, cfg)
        key, sha = archive(q, encode(dict(manifest, kind=kind)).encode())
        statewide = {"mean":{"primary":mean}} if kind == "POLLING_AVERAGE" else {}
        fid = q("""INSERT INTO forecasts(election,house,kind,as_of,calculated_at,model_version,
                   seed,manifest_key,manifest_hash,statewide)
                   VALUES ('2027','ASSEMBLY',%s,%s,clock_timestamp(),'3.0',%s,%s,%s,%s) RETURNING id""",
                kind, data["as_of"], cfg.seed, key, sha, encode(statewide))[0][0]
        for rid, weight in avg["weights"].items():
            q("""INSERT INTO forecast_polls(forecast_id,poll_id,review_id,weight)
                 SELECT %s,poll_id,id,%s FROM reviews WHERE id=%s""", fid, weight, rid)
        snapshot = dict(manifest=sha, average=avg)
        if run is not None:
            road = run.road()
            matrix = seats(q, fid, run, road)
            snapshot.update(winners=matrix, districts=run.districts, blocs=run.blocs,
                            seats=run.seats, summary=road)
        key, sha = archive(q, encode(snapshot).encode())
        if preview_job is None:
            q("INSERT INTO publications VALUES (%s,clock_timestamp(),%s,%s)", fid, key, sha)
        else:
            q("INSERT INTO draft_products VALUES (%s,%s,%s,%s)", fid, preview_job, key, sha)
    if preview_job is not None:
        return dict(forecast_id=str(fid), probabilities=road["probabilities"], as_of=data["as_of"])
    return True

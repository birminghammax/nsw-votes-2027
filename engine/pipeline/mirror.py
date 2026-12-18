"""Optional private R2 copy. Never remove or change the PostgreSQL original."""
from hashlib import sha256
import os
import re

from nsw_votes.storage import database


def copy_one(q, client, endpoint, bucket):
    destination = endpoint + "/" + bucket
    rows = q("""SELECT digest,encode(payload,'hex') FROM pipeline_objects o
                WHERE NOT EXISTS (SELECT FROM archive_mirrors m
                  WHERE m.digest=o.digest AND m.destination=%s)
                ORDER BY digest LIMIT 1""", destination)
    if not rows:
        return False
    key, encoded = rows[0]
    payload = bytes.fromhex(encoded)
    if sha256(payload).hexdigest() != key:
        raise ValueError("archive checksum failure")
    params = dict(Bucket=bucket, Key="pg/" + key)
    try:
        client.put_object(**params, Body=payload, IfNoneMatch="*")
    except client.exceptions.ClientError as exc:
        if exc.response["ResponseMetadata"]["HTTPStatusCode"] != 412:
            raise
    with client.get_object(**params)["Body"] as stream:
        if sha256(stream.read(len(payload)+1)).hexdigest() != key:
            raise ValueError("mirror checksum failure")
    q("INSERT INTO archive_mirrors(digest,destination) VALUES (%s,%s) ON CONFLICT DO NOTHING",
      key, destination)
    return True


def main():
    if os.getenv("ENABLE_R2_MIRROR") != "true":
        return
    import boto3
    endpoint = os.environ["R2_ENDPOINT"].rstrip("/")
    if not re.fullmatch(r"https://[a-f0-9]{32}\.r2\.cloudflarestorage\.com", endpoint):
        raise ValueError("expected R2 account endpoint")
    client = boto3.client("s3", endpoint_url=endpoint, region_name="auto",
                          aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
                          aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"])
    for _ in range(50):
        with database(postgres=True) as q:
            if not copy_one(q, client, endpoint, os.environ["R2_BUCKET"]):
                break


if __name__ == "__main__":
    main()
